"""Tests for PDF, DOCX, XLSX, CSV, TXT, JSON, and Image processing."""
from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE_PATH"] = ":memory:"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from docx import Document  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfWriter  # noqa: E402

from app.services.file_processor import FileProcessor  # noqa: E402


class TestFileProcessor(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.fp = FileProcessor(upload_dir=self.tmpdir.name)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_txt_json_csv(self) -> None:
        txt = self.fp.process_upload("notes.txt", b"Salam Morocco")
        self.assertIn("Salam Morocco", txt["extracted_preview"])

        js = self.fp.process_upload("data.json", b'{"project": "NVIDIA Agent AI"}')
        self.assertIn("NVIDIA Agent AI", js["extracted_preview"])

        csv_rec = self.fp.process_upload("table.csv", b"name,score\nAli,95\nSara,98")
        self.assertIn("Ali | 95", csv_rec["extracted_preview"])

    def test_docx_and_xlsx(self) -> None:
        doc = Document()
        doc.add_paragraph("NVIDIA Agent AI Architecture")
        buf = io.BytesIO()
        doc.save(buf)
        res_docx = self.fp.process_upload("spec.docx", buf.getvalue())
        self.assertIn("NVIDIA Agent AI Architecture", res_docx["extracted_preview"])

        wb = Workbook()
        ws = wb.active
        ws.append(["Agent", "Status"])
        ws.append(["Planner", "Active"])
        xbuf = io.BytesIO()
        wb.save(xbuf)
        res_xlsx = self.fp.process_upload("agents.xlsx", xbuf.getvalue())
        self.assertIn("Planner | Active", res_xlsx["extracted_preview"])

    def test_pdf_and_image(self) -> None:
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        pbuf = io.BytesIO()
        writer.write(pbuf)
        res_pdf = self.fp.process_upload("blank.pdf", pbuf.getvalue())
        self.assertEqual(res_pdf["mime_type"], "application/pdf")

        img = Image.new("RGB", (64, 48), color=(118, 185, 0))
        ibuf = io.BytesIO()
        img.save(ibuf, format="PNG")
        res_img = self.fp.process_upload("nvidia_green.png", ibuf.getvalue())
        self.assertTrue(res_img["is_image"])
        self.assertIn("64x48", res_img["extracted_preview"])

    def test_reject_unsupported_extension(self) -> None:
        with self.assertRaises(HTTPException) as ctx:
            self.fp.process_upload("malware.exe", b"MZ...")
        self.assertEqual(ctx.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
