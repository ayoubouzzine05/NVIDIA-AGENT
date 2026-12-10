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


class _StripFunctionPrefix:
    """Remove the `/api/index` prefix Vercel adds when invoking the function.

    Vercel routes every request to this function, and the ASGI scope carries
    the full path (e.g. `/api/index/health`). FastAPI's routes are declared at
    the root (`/health`), so the prefix is stripped before dispatch.
    """

    PREFIX = "/api/index"

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http":
            path = scope.get("path") or "/"
            original = path
            if path == self.PREFIX or path.startswith(self.PREFIX + "/"):
                scope = dict(scope)
                stripped = path[len(self.PREFIX):]
                scope["path"] = stripped or "/"
                scope["root_path"] = ""
            elif path == "/":
                # Vercel may invoke the function directly at "/" for rewrites;
                # keep it as-is so FastAPI's root route (if any) still works.

                scope = dict(scope)
            # Expose the original path for debugging in responses.
            scope["vercel_original_path"] = original
        await self.asgi_app(scope, receive, send)


# Debug route: proves which code version is deployed and what path arrived.
from fastapi import Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402


@app.get("/__version")
async def _version(request: Request):
    return JSONResponse(
        {
            "deployed": "vercel-entry-v3",
            "path": request.scope.get("path"),
            "original": request.scope.get("vercel_original_path"),
            "root_path": request.scope.get("root_path"),
        }
    )


app = _StripFunctionPrefix(app)  # noqa: F811  (ASGI wrapper for Vercel)
__all__ = ["app"]
