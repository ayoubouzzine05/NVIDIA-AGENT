"""Coding Agent: generates code, analyzes files, debugs errors, and runs controlled sandbox checks."""
from __future__ import annotations

import re
import time

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.config import settings
from app.services.nvidia_client import NvidiaAPIError, nvidia_client
from app.services.sandbox_runner import check_python_safety, run_controlled_python_test

_PY_BLOCK_RE = re.compile(r"```(?:python|py)\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


class CodingAgent(BaseAgent):
    name = "Coding"

    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        start = time.monotonic()
        model_used = None
        fallback_used = False
        verified_facts: list[str] = []
        assumptions: list[str] = []
        summary = ""

        # Check any Python code provided directly by the user
        user_py_blocks = _PY_BLOCK_RE.findall(ctx.user_message)
        if user_py_blocks:
            ok, msg = check_python_safety(user_py_blocks[0])
            verified_facts.append(f"User code AST check: {msg}")

        file_snippets = "\n".join(
            f"[{f['original_name']}]\n{f.get('extracted_text', '')[:2000]}"
            for f in ctx.file_records
            if not f.get("is_image")
        )

        if settings.is_nvidia_configured:
            try:
                res = await nvidia_client.chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are the Coding Agent. Provide clean, production-ready code, "
                                "root-cause debugging, and concrete fixes. Never invent APIs."
                            ),
                        },
                        {
                            "role": "user",
                            "content": f"Task: {task_description}\nUser request: {ctx.user_message}\n\nAttached files:\n{file_snippets}",
                        },
                    ],
                    task_type="coding",
                    requested_model=ctx.requested_model,
                    auto_select=ctx.auto_model_selection,
                    temperature=0.2,
                    max_tokens=1200,
                )
                summary = res.get("content", "")
                model_used = res.get("model")
                fallback_used = bool(res.get("fallback_used"))
            except NvidiaAPIError as exc:
                assumptions.append(f"Coding model unavailable ({exc.message}).")

        # Run controlled sandbox check on generated Python code if user asked to test/run
        generated_blocks = _PY_BLOCK_RE.findall(summary)
        test_target = generated_blocks[0] if generated_blocks else (user_py_blocks[0] if user_py_blocks else None)
        sandbox_result = None
        if test_target and any(w in ctx.user_message.lower() for w in ("test", "run", "debug", "fix", "check", "verify")):
            sandbox_result = run_controlled_python_test(test_target)
            if sandbox_result["executed"]:
                status_word = "PASSED" if sandbox_result["passed"] else "FAILED"
                verified_facts.append(f"Controlled sandbox test {status_word}: {sandbox_result['reason']}")
            else:
                assumptions.append(f"Sandbox execution skipped: {sandbox_result['reason']}")

        if not summary:
            summary = "Coding analysis ready. Configure NVIDIA_API_KEY on the backend to generate full AI code solutions."
            assumptions.append("NVIDIA_API_KEY is not configured; full LLM code synthesis skipped.")

        return AgentResult(
            agent_name=self.name,
            task_description=task_description,
            status="completed",
            model_used=model_used or "ast-sandbox-checker",
            fallback_used=fallback_used,
            summary=summary,
            verified_facts=verified_facts,
            assumptions=assumptions,
            artifacts={"sandbox_result": sandbox_result},
            duration_ms=self.elapsed_ms(start),
        )
