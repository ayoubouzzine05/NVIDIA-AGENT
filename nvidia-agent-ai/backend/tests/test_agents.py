"""Multi-agent orchestration and specialized agent unit tests."""
from __future__ import annotations

import asyncio
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

os.environ["DATABASE_PATH"] = ":memory:"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.base import AgentContext  # noqa: E402
from app.agents.orchestrator import MultiAgentOrchestrator  # noqa: E402
from app.agents.planner import PlannerAgent  # noqa: E402
from app.agents.tools_agent import ToolsAgent  # noqa: E402
from app.models.schemas import ChatRequest  # noqa: E402
from app.services.sandbox_runner import check_python_safety, run_controlled_python_test  # noqa: E402


class TestMultiAgentSystem(unittest.TestCase):
    def test_planner_routes_multi_domain_request(self) -> None:
        planner = PlannerAgent()
        ctx = AgentContext(
            conversation_id="conv_test",
            user_message="Search latest NVIDIA NIM models and write python code to test it",
            use_web_search=True,
        )
        res = asyncio.run(planner.run(ctx, "Plan"))
        self.assertEqual(res.status, "completed")
        agents = [t["agent"] for t in ctx.plan_tasks]
        self.assertIn("Research", agents)
        self.assertIn("Coding", agents)

    def test_coding_sandbox_safety_and_execution(self) -> None:
        ok_bad, reason = check_python_safety("import os\nos.system('ls')")
        self.assertFalse(ok_bad)
        self.assertIn("Blocked import", reason)

        ok_good, _ = check_python_safety("x = 2 + 3\nassert x == 5\nprint(x)")
        self.assertTrue(ok_good)

        run_res = run_controlled_python_test("print(2 + 3)")
        self.assertTrue(run_res["executed"])
        self.assertTrue(run_res["passed"])
        self.assertEqual(run_res["stdout"].strip(), "5")

    def test_tools_agent_proposes_confirmation_gated_actions(self) -> None:
        tools = ToolsAgent()
        ctx = AgentContext(
            conversation_id="conv_test2",
            user_message="Open https://build.nvidia.com and remember that my name is Yassine",
            use_memory=True,
        )
        res = asyncio.run(tools.run(ctx, "Execute tools"))
        self.assertEqual(res.status, "awaiting_approval")
        self.assertEqual(len(ctx.pending_actions), 1)
        self.assertEqual(ctx.pending_actions[0].action_type, "open_url")
        self.assertTrue(ctx.pending_actions[0].requires_confirmation)

    def test_orchestrator_with_mocked_nvidia_nim(self) -> None:
        orch = MultiAgentOrchestrator()
        fake_nim = AsyncMock(
            side_effect=[
                {"content": '{"tasks":[{"agent":"Research","task":"Find NVIDIA NIM info"}]}', "model": "meta/llama-3.1-70b-instruct", "fallback_used": False},
                {"content": "NVIDIA NIM inference", "model": "meta/llama-3.1-8b-instruct", "fallback_used": False},
                {"content": "NVIDIA NIM offers OpenAI-compatible inference.", "model": "meta/llama-3.1-70b-instruct", "fallback_used": False},
                {"content": "ها هي المعلومات الموثقة على NVIDIA NIM.", "model": "meta/llama-3.1-70b-instruct", "fallback_used": False},
            ]
        )
        fake_search = AsyncMock(
            return_value={
                "results": [{"title": "NVIDIA NIM Docs", "url": "https://docs.nvidia.com/nim/", "snippet": "Inference microservices.", "source_provider": "duckduckgo"}],
                "available": True,
                "warning": None,
            }
        )
        with patch("app.config.Settings.is_nvidia_configured", True), \
             patch("app.services.nvidia_client.nvidia_client.chat_completion", fake_nim), \
             patch("app.services.web_search.DuckDuckGoFreeSearchProvider.search", fake_search):
            resp = asyncio.run(
                orch.run(ChatRequest(message="What is NVIDIA NIM?", language="darija"))
            )
        self.assertEqual(resp.model_used, "meta/llama-3.1-70b-instruct")
        self.assertEqual(len(resp.sources), 1)
        self.assertEqual(resp.sources[0]["url"], "https://docs.nvidia.com/nim/")
        self.assertIn("NVIDIA NIM", resp.reply)


if __name__ == "__main__":
    unittest.main()
