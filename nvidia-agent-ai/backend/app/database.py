"""SQLite persistence layer (structured for future PostgreSQL/Supabase migration)."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Thread-safe SQLite repository for conversations, memories, files, settings, and agent runs."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or settings.database_path
        self._lock = threading.RLock()
        try:
            if self.db_path != ":memory:":
                Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        except (sqlite3.OperationalError, OSError):
            # Read-only or unwritable filesystem (e.g. Vercel serverless):
            # fall back to an in-memory database so the app still boots.
            self.db_path = ":memory:"
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        try:
            self._init_schema()
        except sqlite3.OperationalError:
            # Read-only filesystem at write time (e.g. serverless): restart
            # with an in-memory database so the API keeps responding.
            self.db_path = ":memory:"
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript(
                """
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    language TEXT NOT NULL DEFAULT 'darija',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    model_used TEXT,
                    agent_steps_json TEXT DEFAULT '[]',
                    sources_json TEXT DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'general',
                    importance INTEGER NOT NULL DEFAULT 3,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS uploaded_files (
                    id TEXT PRIMARY KEY,
                    original_name TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    storage_path TEXT NOT NULL,
                    extracted_text TEXT NOT NULL DEFAULT '',
                    is_image INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agent_runs (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    user_message TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    # --- Settings ---
    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM app_settings WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, utc_now_iso()),
            )
            self._conn.commit()

    def get_all_settings(self) -> dict[str, str]:
        with self._lock:
            rows = self._conn.execute("SELECT key, value FROM app_settings").fetchall()
            return {r["key"]: r["value"] for r in rows}

    # --- Conversations & Messages ---
    def ensure_conversation(
        self, conversation_id: Optional[str], title: str, language: str = "darija"
    ) -> str:
        cid = conversation_id or f"conv_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        with self._lock:
            existing = self._conn.execute(
                "SELECT id FROM conversations WHERE id = ?", (cid,)
            ).fetchone()
            if not existing:
                clean_title = (title.strip()[:60] or "New Conversation")
                self._conn.execute(
                    "INSERT INTO conversations (id, title, language, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (cid, clean_title, language, now, now),
                )
            else:
                self._conn.execute(
                    "UPDATE conversations SET updated_at = ? WHERE id = ?", (now, cid)
                )
            self._conn.commit()
        return cid

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        model_used: Optional[str] = None,
        agent_steps: Optional[list[dict[str, Any]]] = None,
        sources: Optional[list[dict[str, str]]] = None,
    ) -> str:
        mid = f"msg_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, model_used, agent_steps_json, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    conversation_id,
                    role,
                    content,
                    model_used,
                    json.dumps(agent_steps or [], ensure_ascii=False),
                    json.dumps(sources or [], ensure_ascii=False),
                    now,
                ),
            )
            self._conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            self._conn.commit()
        return mid

    def list_conversations(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT c.*, COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_conversation_messages(self, conversation_id: str, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT id, conversation_id, role, content, model_used, agent_steps_json, sources_json, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()
            result = []
            for r in rows:
                item = dict(r)
                item["agent_steps"] = json.loads(item.pop("agent_steps_json") or "[]")
                item["sources"] = json.loads(item.pop("sources_json") or "[]")
                result.append(item)
            return result

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
            self._conn.commit()
            return cur.rowcount > 0

    # --- Memories ---
    def add_memory(self, content: str, category: str = "general", importance: int = 3) -> dict[str, Any]:
        mid = f"mem_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        with self._lock:
            # Avoid exact duplicate memories
            dup = self._conn.execute(
                "SELECT id, content, category, importance, created_at FROM memories WHERE lower(content) = lower(?)",
                (content.strip(),),
            ).fetchone()
            if dup:
                return dict(dup)
            self._conn.execute(
                "INSERT INTO memories (id, content, category, importance, created_at) VALUES (?, ?, ?, ?, ?)",
                (mid, content.strip(), category, importance, now),
            )
            self._conn.commit()
            return {
                "id": mid,
                "content": content.strip(),
                "category": category,
                "importance": importance,
                "created_at": now,
            }

    def list_memories(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, content, category, importance, created_at FROM memories ORDER BY importance DESC, created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_memory(self, memory_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def clear_memories(self) -> int:
        with self._lock:
            cur = self._conn.execute("DELETE FROM memories")
            self._conn.commit()
            return cur.rowcount

    # --- Uploaded Files ---
    def save_file_record(
        self,
        file_id: str,
        original_name: str,
        mime_type: str,
        size_bytes: int,
        storage_path: str,
        extracted_text: str,
        is_image: bool,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO uploaded_files (id, original_name, mime_type, size_bytes, storage_path, extracted_text, is_image, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    file_id,
                    original_name,
                    mime_type,
                    size_bytes,
                    storage_path,
                    extracted_text,
                    1 if is_image else 0,
                    now,
                ),
            )
            self._conn.commit()
            return {
                "id": file_id,
                "original_name": original_name,
                "mime_type": mime_type,
                "size_bytes": size_bytes,
                "is_image": is_image,
                "extracted_preview": extracted_text[:400],
                "created_at": now,
            }

    def get_file_record(self, file_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_files(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, original_name, mime_type, size_bytes, is_image, substr(extracted_text, 1, 300) AS extracted_preview, created_at FROM uploaded_files ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_file_record(self, file_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
            ).fetchone()
            if not row:
                return None
            self._conn.execute("DELETE FROM uploaded_files WHERE id = ?", (file_id,))
            self._conn.commit()
            return dict(row)

    # --- Agent Runs ---
    def save_agent_run(
        self, conversation_id: str, user_message: str, steps: list[dict[str, Any]], status: str
    ) -> str:
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        with self._lock:
            self._conn.execute(
                "INSERT INTO agent_runs (id, conversation_id, user_message, steps_json, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    conversation_id,
                    user_message[:500],
                    json.dumps(steps, ensure_ascii=False),
                    status,
                    utc_now_iso(),
                ),
            )
            self._conn.commit()
        return run_id

    def list_agent_runs(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, conversation_id, user_message, steps_json, status, created_at FROM agent_runs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["steps"] = json.loads(d.pop("steps_json") or "[]")
                out.append(d)
            return out


db = Database()
