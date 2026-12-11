"""Vercel serverless entrypoint for the FastAPI backend.

Vercel's Python runtime needs a top-level `app` in this function file. The
actual FastAPI app lives in app/main.py, which already includes:
- a /api/index prefix-stripping ASGI wrapper for Vercel routing
- read-only-filesystem handling (SQLite/uploads -> /tmp on Vercel)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

if os.getenv("VERCEL"):
    os.environ["DATABASE_PATH"] = "/tmp/data/nvidia_agent.db"
    os.environ["UPLOAD_DIR"] = "/tmp/data/uploads"
else:
    os.environ.setdefault("DATABASE_PATH", "/tmp/data/nvidia_agent.db")
    os.environ.setdefault("UPLOAD_DIR", "/tmp/data/uploads")
Path("/tmp/data").mkdir(parents=True, exist_ok=True)

from app.main import app  # noqa: E402,F401  (already wrapped for Vercel)

__all__ = ["app"]
