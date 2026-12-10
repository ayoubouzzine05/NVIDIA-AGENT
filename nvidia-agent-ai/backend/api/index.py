"""Vercel serverless entrypoint for the FastAPI backend.

Vercel's Python runtime looks for a top-level ASGI/WSGI `app` exported from
this module. The actual application lives in `app/main.py`; this shim makes
it discoverable while keeping the FastAPI codebase unchanged.

Important serverless constraints handled here:
- Vercel's filesystem is read-only except /tmp, so the SQLite database and
  upload directory are redirected to /tmp before the app is imported.
- Each lambda invocation may reuse a warm /tmp, so the data survives between
  requests on the same instance (not across cold starts - use a real DB like
  Supabase/Postgres for production persistence).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Make the backend package importable when Vercel sets the root to backend/api.
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

# --- Serverless-safe paths (read-only FS except /tmp) -----------------------
# On Vercel the project filesystem is read-only; only /tmp is writable.
if os.getenv("VERCEL"):
    os.environ["DATABASE_PATH"] = "/tmp/data/nvidia_agent.db"
    os.environ["UPLOAD_DIR"] = "/tmp/data/uploads"
else:
    os.environ.setdefault("DATABASE_PATH", "/tmp/data/nvidia_agent.db")
    os.environ.setdefault("UPLOAD_DIR", "/tmp/data/uploads")
Path("/tmp/data").mkdir(parents=True, exist_ok=True)

from app.main import app  # noqa: E402  (import after env is configured)

# Vercel's Python runtime detects `app` (ASGI) automatically.
__all__ = ["app"]
