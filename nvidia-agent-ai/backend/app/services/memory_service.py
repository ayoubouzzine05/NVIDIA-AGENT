"""Persistent user memory service with relevance retrieval and user-controlled toggles."""
from __future__ import annotations

import re
from typing import Any

from app.database import db

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u0600-\u06FF_]{2,}")


class MemoryService:
    """Manages persistent user memories and retrieves relevant context for agent prompts."""

    def is_enabled(self) -> bool:
        val = db.get_setting("memory_enabled", "true")
        return val.lower() != "false"

    def save_memory(self, content: str, category: str = "general", importance: int = 3) -> dict[str, Any] | None:
        if not self.is_enabled():
            return None
        return db.add_memory(content=content, category=category, importance=importance)

    def retrieve_relevant(self, query: str, limit: int = 6) -> list[dict[str, Any]]:
        if not self.is_enabled():
            return []
        all_memories = db.list_memories(limit=150)
        if not all_memories:
            return []
        query_tokens = {t.lower() for t in _TOKEN_RE.findall(query)}
        scored: list[tuple[float, dict[str, Any]]] = []
        for mem in all_memories:
            mem_tokens = {t.lower() for t in _TOKEN_RE.findall(mem["content"])}
            overlap = len(query_tokens & mem_tokens)
            score = overlap * 2.0 + float(mem.get("importance", 3)) * 0.5
            scored.append((score, mem))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in scored[:limit]]

    def extract_candidate_memories(self, user_message: str) -> list[tuple[str, str, int]]:
        """Identify explicit user facts/preferences worth persisting (e.g., 'remember that...', 'my name is...')."""
        lower = user_message.lower().strip()
        candidates: list[tuple[str, str, int]] = []
        triggers = [
            "remember that ",
            "don't forget ",
            "my name is ",
            "i prefer ",
            "je préfère ",
            "mon nom est ",
            "tذكر ",
            "عقل على ",
            "سميتي ",
            "كنفضل ",
        ]
        for trig in triggers:
            if trig in lower:
                candidates.append((user_message.strip()[:400], "preference", 4))
                break
        return candidates


memory_service = MemoryService()
