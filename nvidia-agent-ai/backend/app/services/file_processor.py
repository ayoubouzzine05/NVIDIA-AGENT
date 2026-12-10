"""Safe file upload handling and text/image extraction for PDF, DOCX, XLSX, CSV, TXT, JSON, and Images."""
from __future__ import annotations

import base64
import csv
import io
import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
from docx import Document

from app.config import settings
from app.database import db
from app.security import sanitize_filename

ALLOWED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".json": "application/json",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class FileProcessor:
    """Extracts structured text and image payloads from uploaded documents safely."""

    def __init__(self, upload_dir: str | None = None) -> None:
        self.upload_dir = Path(upload_dir or settings.upload_dir)
        try:
            self.upload_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            # Read-only filesystem (e.g. Vercel serverless): fall back to /tmp.
            self.upload_dir = Path("/tmp/data/uploads")
            self.upload_dir.mkdir(parents=True, exist_ok=True)

    def process_upload(self, filename: str, content_bytes: bytes, content_type: str | None = None) -> dict[str, Any]:
        clean_name = sanitize_filename(filename)
        ext = Path(clean_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            )

        size_bytes = len(content_bytes)
        if size_bytes == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
        if size_bytes > settings.max_upload_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds {settings.max_upload_size_mb} MB limit.",
            )

        file_id = f"file_{uuid.uuid4().hex[:12]}"
        target_path = (self.upload_dir / f"{file_id}{ext}").resolve()
        if not str(target_path).startswith(str(self.upload_dir.resolve())):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path.")

        target_path.write_bytes(content_bytes)
        is_image = ext in IMAGE_EXTENSIONS
        mime_type = content_type or ALLOWED_EXTENSIONS[ext]

        try:
            extracted_text = self._extract_content(ext, content_bytes)
        except Exception as exc:
            target_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to parse {ext} file: {exc}",
            ) from exc

        return db.save_file_record(
            file_id=file_id,
            original_name=clean_name,
            mime_type=mime_type,
            size_bytes=size_bytes,
            storage_path=str(target_path),
            extracted_text=extracted_text,
            is_image=is_image,
        )

    def _extract_content(self, ext: str, data: bytes) -> str:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(data))
            pages = []
            for idx, page in enumerate(reader.pages[:40], start=1):
                txt = (page.extract_text() or "").strip()
                if txt:
                    pages.append(f"[Page {idx}]\n{txt}")
            return "\n\n".join(pages)[:40000] or "[PDF contains no extractable text]"

        if ext == ".docx":
            doc = Document(io.BytesIO(data))
            parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables[:10]:
                for row in table.rows[:50]:
                    cells = [c.text.strip() for c in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
            return "\n".join(parts)[:40000] or "[Empty DOCX]"

        if ext == ".xlsx":
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            sheets_out = []
            for name in wb.sheetnames[:10]:
                ws = wb[name]
                rows_txt = [f"[Sheet: {name}]"]
                for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                    if r_idx > 200:
                        rows_txt.append("... (truncated)")
                        break
                    vals = ["" if v is None else str(v) for v in row]
                    if any(vals):
                        rows_txt.append(" | ".join(vals))
                sheets_out.append("\n".join(rows_txt))
            wb.close()
            return "\n\n".join(sheets_out)[:40000] or "[Empty XLSX]"

        if ext == ".csv":
            text = data.decode("utf-8", errors="replace")
            reader = csv.reader(io.StringIO(text))
            rows = []
            for i, row in enumerate(reader):
                if i >= 250:
                    rows.append("... (truncated)")
                    break
                rows.append(" | ".join(row))
            return "\n".join(rows)[:40000]

        if ext == ".json":
            parsed = json.loads(data.decode("utf-8", errors="replace"))
            return json.dumps(parsed, indent=2, ensure_ascii=False)[:40000]

        if ext == ".txt":
            return data.decode("utf-8", errors="replace")[:40000]

        if ext in IMAGE_EXTENSIONS:
            with Image.open(io.BytesIO(data)) as img:
                return f"Image metadata: format={img.format}, size={img.width}x{img.height}, mode={img.mode}"

        return ""

    @staticmethod
    def get_image_data_uri(file_record: dict[str, Any]) -> str | None:
        if not file_record.get("is_image"):
            return None
        path = Path(file_record["storage_path"])
        if not path.exists():
            return None
        raw = path.read_bytes()
        if len(raw) > 4 * 1024 * 1024:
            return None
        b64 = base64.b64encode(raw).decode("ascii")
        mime = file_record.get("mime_type") or "image/png"
        return f"data:{mime};base64,{b64}"


file_processor = FileProcessor()
