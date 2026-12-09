"""API integration tests for NVIDIA Agent AI backend."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

os.environ["DATABASE_PATH"] = ":memory:"
os.environ["RATE_LIMIT_PER_MINUTE"] = "120"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402


class TestBackendAPI(unittest.TestCase):
    def setUp(self) -> None:
        settings.app_api_token = "test-token-123"
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer test-token-123"}

    def test_health_open(self) -> None:
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["database"], "sqlite")

    def test_auth_required_on_protected_routes(self) -> None:
        resp = self.client.get("/api/models")
        self.assertEqual(resp.status_code, 401)
        resp_bad = self.client.get("/api/models", headers={"Authorization": "Bearer wrong"})
        self.assertEqual(resp_bad.status_code, 401)

    def test_models_discovery_fallback(self) -> None:
        resp = self.client.get("/api/models", headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        models = resp.json()
        self.assertGreaterEqual(len(models), 3)
        self.assertTrue(any("llama" in m["id"] for m in models))

    def test_settings_get_and_update_no_key_leak(self) -> None:
        resp = self.client.get("/api/settings", headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertNotIn("nvidia_api_key", body)

        upd = self.client.put(
            "/api/settings",
            headers=self.headers,
            json={"default_language": "fr", "auto_model_selection": False},
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["default_language"], "fr")
        self.assertFalse(upd.json()["auto_model_selection"])

    def test_chat_and_conversations_and_activity(self) -> None:
        with patch("app.services.web_search.DuckDuckGoFreeSearchProvider.search", new=AsyncMock(return_value={"results": [], "available": False, "warning": "offline"})):
            resp = self.client.post(
                "/api/chat",
                headers=self.headers,
                json={"message": "Salam, write a python function to add two numbers", "language": "darija"},
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("conversation_id", data)
        self.assertGreaterEqual(len(data["agent_steps"]), 2)
        agent_names = [s["agent_name"] for s in data["agent_steps"]]
        self.assertIn("Planner", agent_names)
        self.assertIn("Supervisor", agent_names)

        convs = self.client.get("/api/conversations", headers=self.headers)
        self.assertEqual(convs.status_code, 200)
        self.assertTrue(any(c["id"] == data["conversation_id"] for c in convs.json()))

        activity = self.client.get("/api/agents/activity", headers=self.headers)
        self.assertEqual(activity.status_code, 200)
        self.assertGreaterEqual(len(activity.json()), 1)

    def test_chat_stream_sse(self) -> None:
        resp = self.client.post(
            "/api/chat/stream",
            headers=self.headers,
            json={"message": "Bonjour", "language": "fr", "use_web_search": False},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp.headers["content-type"])
        self.assertIn('"type": "agent_step"', resp.text)
        self.assertIn('"type": "done"', resp.text)


if __name__ == "__main__":
    unittest.main()
