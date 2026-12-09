"""Supervisor Agent: coordinates outputs, detects conflicts, and produces the final multilingual response."""
from __future__ import annotations

import time
from typing import Any

from app.agents.base import LANGUAGE_LABELS, AgentContext, AgentResult, BaseAgent
from app.config import settings
from app.services.nvidia_client import NvidiaAPIError, nvidia_client


class SupervisorAgent(BaseAgent):
    name = "Supervisor"

    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        start = time.monotonic()
        conflicts = self._detect_conflicts(ctx)
        all_sources: list[dict[str, str]] = []
        seen_urls: set[str] = set()
        for res in ctx.agent_outputs.values():
            for s in res.sources:
                url = s.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_sources.append(s)

        memory_context = "\n".join(f"- {m['content']}" for m in ctx.memories) if ctx.memories else "None"
        history_msgs = [
            {"role": m["role"], "content": m["content"]}
            for m in ctx.history[-6:]
            if m.get("role") in ("user", "assistant")
        ]

        agent_briefs = []
        for name, res in ctx.agent_outputs.items():
            agent_briefs.append(
                f"### {name} Agent ({res.status})\n"
                f"Summary: {res.summary}\n"
                f"Verified: {'; '.join(res.verified_facts) or 'None'}\n"
                f"Assumptions/Gaps: {'; '.join(res.assumptions) or 'None'}"
            )
        if conflicts:
            agent_briefs.append("### Detected Conflicts / Warnings\n" + "\n".join(f"- {c}" for c in conflicts))
        if ctx.pending_actions:
            agent_briefs.append(
                "### Pending Android Actions (Require User Confirmation)\n"
                + "\n".join(f"- {a.title}: {a.description}" for a in ctx.pending_actions)
            )

        target_lang = LANGUAGE_LABELS.get(ctx.language, LANGUAGE_LABELS["darija"])
        system_prompt = (
            "You are the Supervisor Agent of NVIDIA Agent AI. "
            f"Respond in {target_lang}. "
            "Synthesize the specialized agents' verified outputs clearly and accurately. "
            "Explicitly mention any detected conflicts, unverified assumptions, or pending Android actions requiring user confirmation. "
            "Include clickable source URLs when Research Agent provided them. Never invent facts or URLs."
        )

        messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        messages.extend(history_msgs)
        messages.append(
            {
                "role": "user",
                "content": (
                    f"User request: {ctx.user_message}\n\n"
                    f"Relevant saved memories:\n{memory_context}\n\n"
                    f"Agent reports:\n" + "\n\n".join(agent_briefs)
                ),
            }
        )

        model_used = None
        fallback_used = False
        reply = ""
        assumptions: list[str] = list(conflicts)

        if settings.is_nvidia_configured:
            try:
                res = await nvidia_client.chat_completion(
                    messages=messages,
                    task_type="general",
                    requested_model=ctx.requested_model,
                    auto_select=ctx.auto_model_selection,
                    temperature=0.3,
                    max_tokens=1500,
                )
                reply = res.get("content", "").strip()
                model_used = res.get("model")
                fallback_used = bool(res.get("fallback_used"))
            except NvidiaAPIError as exc:
                ctx.warnings.append(f"NVIDIA API error: {exc.message}")
                assumptions.append(exc.message)

        if not reply:
            reply = self._offline_synthesis(ctx, conflicts)
            if not settings.is_nvidia_configured:
                ctx.warnings.append(
                    "NVIDIA_API_KEY is not configured on the backend. Multi-agent pipeline ran in local/offline mode."
                )

        return AgentResult(
            agent_name=self.name,
            task_description=task_description,
            status="completed",
            model_used=model_used or "local-supervisor-fallback",
            fallback_used=fallback_used,
            summary=reply,
            verified_facts=[f"Reviewed {len(ctx.agent_outputs)} agent report(s)."],
            assumptions=assumptions,
            sources=all_sources,
            duration_ms=self.elapsed_ms(start),
        )

    @staticmethod
    def _detect_conflicts(ctx: AgentContext) -> list[str]:
        conflicts: list[str] = []
        research = ctx.agent_outputs.get("Research")
        coding = ctx.agent_outputs.get("Coding")
        if research and not research.sources and research.status == "completed":
            conflicts.append("Research Agent could not verify claims with live web sources.")
        if coding and coding.artifacts.get("sandbox_result"):
            sr = coding.artifacts["sandbox_result"]
            if sr.get("executed") and not sr.get("passed"):
                conflicts.append(f"Coding Agent sandbox test failed: {sr.get('reason')}")
        return conflicts

    @staticmethod
    def _offline_synthesis(ctx: AgentContext, conflicts: list[str]) -> str:
        parts = []
        if ctx.language == "darija":
            parts.append("مرحبا! النظام متعدد الوكلاء (Multi-Agent) خدم الطلب ديالك، ولكن مفتاح NVIDIA API مازال ما مضبوطش فالسيرفر.")
        elif ctx.language == "ar":
            parts.append("تم تشغيل نظام الوكلاء المتعددين، لكن مفتاح NVIDIA API غير مضبوط حالياً في الخادم.")
        elif ctx.language == "fr":
            parts.append("Le pipeline multi-agents a traité votre demande, mais la clé NVIDIA_API_KEY n'est pas encore configurée sur le backend.")
        else:
            parts.append("The multi-agent pipeline processed your request, but NVIDIA_API_KEY is not yet configured on the backend.")

        for name, res in ctx.agent_outputs.items():
            if res.summary:
                parts.append(f"**{name} Agent**: {res.summary[:500]}")
        if conflicts:
            parts.append("**Warnings**: " + " | ".join(conflicts))
        if ctx.pending_actions:
            parts.append("**Pending Confirmations**: " + ", ".join(a.title for a in ctx.pending_actions))
        return "\n\n".join(parts)
