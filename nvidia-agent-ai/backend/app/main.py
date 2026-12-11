"""FastAPI application entrypoint for NVIDIA Agent AI backend."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from app.agents.orchestrator import orchestrator
from app.config import settings
from app.database import db
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    MemoryCreate,
    MemoryItem,
    ModelInfo,
    SearchRequest,
    SettingsResponse,
    SettingsUpdate,
)
from app.security import verify_app_auth
from app.services.file_processor import file_processor
from app.services.nvidia_client import nvidia_client
from app.services.web_search import get_search_provider

app = FastAPI(
    title="NVIDIA Agent AI Backend",
    description="Multi-Agent AI Assistant powered by NVIDIA NIM API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "nvidia-agent-ai-backend",
        "nvidia_configured": settings.is_nvidia_configured,
        "nvidia_base_url": nvidia_client.get_base_url(),
        "database": "sqlite",
    }


@app.post("/api/chat", response_model=ChatResponse, dependencies=[Depends(verify_app_auth)])
async def chat(req: ChatRequest) -> ChatResponse:
    try:
        return await orchestrator.run(req)
    except Exception as exc:  # expose the real error for debugging serverless
        import traceback

        return JSONResponse(  # type: ignore[return-value]
            status_code=500,
            content={
                "detail": f"{type(exc).__name__}: {str(exc)[:400]}",
                "trace": traceback.format_exc()[-1200:],
            },
        )


@app.post("/api/chat/stream", dependencies=[Depends(verify_app_auth)])
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    return StreamingResponse(
        orchestrator.run_stream(req),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/models", response_model=list[ModelInfo], dependencies=[Depends(verify_app_auth)])
async def list_models(refresh: bool = False) -> list[ModelInfo]:
    return await nvidia_client.list_models(force_refresh=refresh)


@app.get("/api/conversations", dependencies=[Depends(verify_app_auth)])
async def list_conversations() -> list[dict[str, Any]]:
    return db.list_conversations()


@app.get("/api/conversations/{conversation_id}", dependencies=[Depends(verify_app_auth)])
async def get_conversation(conversation_id: str) -> dict[str, Any]:
    messages = db.get_conversation_messages(conversation_id)
    return {"conversation_id": conversation_id, "messages": messages}


@app.delete("/api/conversations/{conversation_id}", dependencies=[Depends(verify_app_auth)])
async def delete_conversation(conversation_id: str) -> dict[str, bool]:
    deleted = db.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return {"deleted": True}


@app.get("/api/agents/activity", dependencies=[Depends(verify_app_auth)])
async def get_agent_activity() -> list[dict[str, Any]]:
    return db.list_agent_runs()


@app.post("/api/files/upload", dependencies=[Depends(verify_app_auth)])
async def upload_file(file: UploadFile = File(...)) -> dict[str, Any]:
    content = await file.read()
    return file_processor.process_upload(
        filename=file.filename or "upload.txt",
        content_bytes=content,
        content_type=file.content_type,
    )


@app.get("/api/files", dependencies=[Depends(verify_app_auth)])
async def list_files() -> list[dict[str, Any]]:
    return db.list_files()


@app.get("/api/files/{file_id}", dependencies=[Depends(verify_app_auth)])
async def get_file(file_id: str) -> dict[str, Any]:
    rec = db.get_file_record(file_id)
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return {
        "id": rec["id"],
        "original_name": rec["original_name"],
        "mime_type": rec["mime_type"],
        "size_bytes": rec["size_bytes"],
        "is_image": bool(rec["is_image"]),
        "extracted_text": rec["extracted_text"],
        "created_at": rec["created_at"],
    }


@app.delete("/api/files/{file_id}", dependencies=[Depends(verify_app_auth)])
async def delete_file(file_id: str) -> dict[str, bool]:
    rec = db.delete_file_record(file_id)
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    Path(rec["storage_path"]).unlink(missing_ok=True)
    return {"deleted": True}


@app.get("/api/memories", response_model=list[MemoryItem], dependencies=[Depends(verify_app_auth)])
async def list_memories() -> list[dict[str, Any]]:
    return db.list_memories()


@app.post("/api/memories", response_model=MemoryItem, dependencies=[Depends(verify_app_auth)])
async def create_memory(item: MemoryCreate) -> dict[str, Any]:
    return db.add_memory(content=item.content, category=item.category, importance=item.importance)


@app.delete("/api/memories/{memory_id}", dependencies=[Depends(verify_app_auth)])
async def delete_memory(memory_id: str) -> dict[str, bool]:
    deleted = db.delete_memory(memory_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    return {"deleted": True}


@app.delete("/api/memories", dependencies=[Depends(verify_app_auth)])
async def clear_memories() -> dict[str, int]:
    count = db.clear_memories()
    return {"deleted_count": count}


@app.post("/api/search", dependencies=[Depends(verify_app_auth)])
async def web_search(req: SearchRequest) -> dict[str, Any]:
    provider = get_search_provider()
    return await provider.search(req.query, max_results=req.max_results)


@app.get("/api/settings", response_model=SettingsResponse, dependencies=[Depends(verify_app_auth)])
async def get_settings() -> SettingsResponse:
    return SettingsResponse(
        nvidia_configured=settings.is_nvidia_configured,
        nvidia_key_preview=settings.masked_nvidia_key(),
        nvidia_base_url=nvidia_client.get_base_url(),
        default_model=db.get_setting("default_model", settings.nvidia_default_model) or settings.nvidia_default_model,
        auto_model_selection=(db.get_setting("auto_model_selection", "true") or "true").lower() == "true",
        default_language=(db.get_setting("default_language", "darija") or "darija"),  # type: ignore[arg-type]
        memory_enabled=(db.get_setting("memory_enabled", "true") or "true").lower() == "true",
        web_search_enabled=(db.get_setting("web_search_enabled", "true") or "true").lower() == "true",
        web_search_provider=settings.web_search_provider,
    )


@app.put("/api/settings", response_model=SettingsResponse, dependencies=[Depends(verify_app_auth)])
async def update_settings(payload: SettingsUpdate) -> SettingsResponse:
    if payload.nvidia_base_url is not None and payload.nvidia_base_url.startswith("http"):
        db.set_setting("nvidia_base_url", payload.nvidia_base_url.rstrip("/"))
    if payload.default_model is not None:
        db.set_setting("default_model", payload.default_model.strip())
    if payload.auto_model_selection is not None:
        db.set_setting("auto_model_selection", "true" if payload.auto_model_selection else "false")
    if payload.default_language is not None:
        db.set_setting("default_language", payload.default_language)
    if payload.memory_enabled is not None:
        db.set_setting("memory_enabled", "true" if payload.memory_enabled else "false")
    if payload.web_search_enabled is not None:
        db.set_setting("web_search_enabled", "true" if payload.web_search_enabled else "false")
    return await get_settings()

# --- Vercel serverless routing shim -----------------------------------------
# Vercel's Python runtime may invoke this app at /api/index/<path> depending on
# how the project was built (framework detection vs. api/ function). Strip the
# prefix so the FastAPI routes (/health, /api/chat, ...) always resolve, and
# keep the original path available for debugging.
class _StripVercelPrefix:
    PREFIX = "/api/index"

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http":
            path = scope.get("path") or "/"
            original = path
            if path == self.PREFIX or path.startswith(self.PREFIX + "/"):
                scope = dict(scope)
                scope["path"] = path[len(self.PREFIX):] or "/"
                scope["root_path"] = ""
            scope["vercel_original_path"] = original
        await self.asgi_app(scope, receive, send)


@app.get("/__version")
async def _version_probe() -> dict[str, Any]:
    from fastapi import Request as _Req  # local import to avoid cycles

    return {"deployed": "main-wrapper-v5"}

# Export the wrapped ASGI app for Vercel (and any ASGI server).
app = _StripVercelPrefix(app)  # type: ignore[assignment]
