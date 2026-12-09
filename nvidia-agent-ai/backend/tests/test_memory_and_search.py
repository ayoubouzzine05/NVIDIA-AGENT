"""Tests for SQLite persistent memory and web search graceful fallback."""
from __future__ import annotations

import asyncio
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

os.environ["DATABASE_PATH"] = ":memory:"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import db  # noqa: E402
from app.services.memory_service import memory_service  # noqa: E402
from app.services.web_search import DuckDuckGoFreeSearchProvider  # noqa: E402


class TestMemoryAndSearch(unittest.TestCase):
    def setUp(self) -> None:
        db.clear_memories()
        db.set_setting("memory_enabled", "true")

    def test_memory_crud_and_relevance(self) -> None:
        m1 = memory_service.save_memory("User lives in Tangier, Morocco", category="profile", importance=5)
        m2 = memory_service.save_memory("User prefers Python FastAPI backend", category="tech", importance=4)
        self.assertIsNotNone(m1)
        self.assertIsNotNone(m2)

        relevant = memory_service.retrieve_relevant("FastAPI Python backend", limit=1)
        self.assertEqual(len(relevant), 1)
        self.assertIn("FastAPI", relevant[0]["content"])

        deleted = db.delete_memory(m1["id"])
        self.assertTrue(deleted)

    def test_memory_toggle_respected(self) -> None:
        db.set_setting("memory_enabled", "false")
        saved = memory_service.save_memory("Should not save", category="general")
        self.assertIsNone(saved)
        self.assertEqual(memory_service.retrieve_relevant("Should"), [])
        db.set_setting("memory_enabled", "true")

    def test_web_search_handles_network_unavailable_gracefully(self) -> None:
        provider = DuckDuckGoFreeSearchProvider()
        with patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=OSError("Offline"))):
            res = asyncio.run(provider.search("NVIDIA NIM"))
        self.assertFalse(res["available"])
        self.assertEqual(res["results"], [])
        self.assertIsNotNone(res["warning"])


if __name__ == "__main__":
    unittest.main()
