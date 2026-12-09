"""Planner Agent: understands complex requests, decomposes into steps, and assigns specialized agents."""
from __future__ import annotations

import json
import re
import time
from typing import Any

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.config import settings
from app.services.nvidia_client import NvidiaAPIError, nvidia_client


class PlannerAgent(BaseAgent):
    name = "Planner"

    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        start = time.monotonic()
        model_used = None
        fallback_used = False
        tasks: list[dict[str, str]] = []
        assumptions: list[str] = []

        if settings.is_nvidia_configured:
            prompt = (
                "You are the Planner Agent in a multi-agent system. "
                "Analyze the user request and return ONLY valid JSON with key 'tasks': a list of objects "
                "{'agent': 'Research'|'Coding'|'Tools', 'task': '<concise actionable task>'}. "
                "Include 'Research' if web/current facts are needed, 'Coding' if code/debugging is needed, "
                "and 'Tools' if uploaded files, memory saving, or Android device actions (open URL/app, reminder, share) are needed. "
                f"Attached files count: {len(ctx.file_records)}. Web search enabled: {ctx.use_web_search}.\n"
                f"User request: {ctx.user_message}"
            )
            try:
                res = await nvidia_client.chat_completion(
                    messages=[
                        {"role": "system", "content": "Return compact JSON only."},
                        {"role": "user", "content": prompt},
                    ],
                    task_type="planning",
                    requested_model=ctx.requested_model,
                    auto_select=ctx.auto_model_selection,
                    temperature=0.1,
                    max_tokens=450,
                )
                model_used = res.get("model")
                fallback_used = bool(res.get("fallback_used"))
                tasks = self._parse_tasks_json(res.get("content", ""))
            except NvidiaAPIError as exc:
                assumptions.append(f"Planner fell back to deterministic routing ({exc.message}).")

        if not tasks:
            tasks = self._heuristic_plan(ctx)

        ctx.plan_tasks = tasks
        summary = " -> ".join(f"{t['agent']}: {t['task']}" for t in tasks)
        return AgentResult(
            agent_name=self.name,
            task_description=task_description,
            status="completed",
            model_used=model_used or "deterministic-planner",
            fallback_used=fallback_used,
            summary=summary or "Direct synthesis via Supervisor.",
            verified_facts=[f"Planned {len(tasks)} specialized task(s)."],
            assumptions=assumptions,
            artifacts={"tasks": tasks},
            duration_ms=self.elapsed_ms(start),
        )

    @staticmethod
    def _parse_tasks_json(raw: str) -> list[dict[str, str]]:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
            raw_tasks = data.get("tasks", [])
            valid: list[dict[str, str]] = []
            for item in raw_tasks:
                agent = str(item.get("agent", "")).strip()
                task = str(item.get("task", "")).strip()
                if agent in {"Research", "Coding", "Tools"} and task:
                    valid.append({"agent": agent, "task": task})
            return valid[:4]
        except Exception:
            return []

    @staticmethod
    def _heuristic_plan(ctx: AgentContext) -> list[dict[str, str]]:
        msg = ctx.user_message.lower()
        tasks: list[dict[str, str]] = []

        needs_tools = bool(ctx.file_records) or any(
            kw in msg
            for kw in (
                "remember",
                "عقل",
                "open ",
                "افتح",
                "ouvrir",
                "reminder",
                "تذكير",
                "rappel",
                "share",
                "بارطاجي",
                "file",
                "document",
                "pdf",
                "image",
            )
        )
        needs_coding = any(
            kw in msg
            for kw in (
                "code",
                "python",
                "typescript",
                "react",
                "fastapi",
                "bug",
                "error",
                "debug",
                "script",
                "function",
                "apk",
                "برمجة",
                "كود",
            )
        )
        needs_research = ctx.use_web_search and any(
            kw in msg
            for kw in (
                "search",
                "latest",
                "news",
                "price",
                "weather",
                "who is",
                "what is",
                "how to",
                "بحث",
                "قلب",
                "أخبار",
                "تمن",
                "chercher",
                "nvidia",
                "2025",
                "2026",
            )
        )

        if needs_tools:
            tasks.append({"agent": "Tools", "task": "Process attached files, memory updates, or device actions."})
        if needs_research:
            tasks.append({"agent": "Research", "task": f"Search and verify information for: {ctx.user_message[:140]}"})
        if needs_coding:
            tasks.append({"agent": "Coding", "task": f"Analyze or generate code and verify syntax for: {ctx.user_message[:140]}"})

        if not tasks and ctx.use_web_search and len(msg.split()) >= 4 and "?" in msg:
            tasks.append({"agent": "Research", "task": f"Verify factual context for: {ctx.user_message[:140]}"})

        return tasks
