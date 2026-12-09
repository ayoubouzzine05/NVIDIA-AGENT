"""Research Agent: generates search queries, collects web results, separates verified facts from assumptions."""
from __future__ import annotations

import time
from typing import Any

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.config import settings
from app.services.nvidia_client import NvidiaAPIError, nvidia_client
from app.services.web_search import fetch_page_excerpt, get_search_provider


class ResearchAgent(BaseAgent):
    name = "Research"

    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        start = time.monotonic()
        if not ctx.use_web_search:
            return AgentResult(
                agent_name=self.name,
                task_description=task_description,
                status="skipped",
                summary="Web search disabled by user settings.",
                duration_ms=self.elapsed_ms(start),
            )

        query = await self._generate_query(ctx, task_description)
        provider = get_search_provider()
        search_out = await provider.search(query, max_results=5)

        results: list[dict[str, str]] = search_out.get("results", [])
        warning: str | None = search_out.get("warning")
        verified_facts: list[str] = []
        assumptions: list[str] = []
        sources: list[dict[str, str]] = []

        if warning:
            ctx.warnings.append(warning)
            assumptions.append(warning)

        excerpts: list[str] = []
        for idx, item in enumerate(results):
            sources.append({"title": item["title"], "url": item["url"]})
            verified_facts.append(f"{item['title']}: {item['snippet']} ({item['url']})")
            if idx < 2:
                page_txt = await fetch_page_excerpt(item["url"], max_chars=1200)
                if page_txt:
                    excerpts.append(f"[{item['title']}] {page_txt}")

        summary = ""
        model_used = None
        fallback_used = False

        if results and settings.is_nvidia_configured:
            evidence_text = "\n".join(verified_facts + excerpts)[:6000]
            try:
                res = await nvidia_client.chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are the Research Agent. Summarize ONLY verified facts from the provided sources. "
                                "Explicitly list any gaps or assumptions separately. Include source URLs."
                            ),
                        },
                        {
                            "role": "user",
                            "content": f"Question: {ctx.user_message}\n\nSearch query: {query}\n\nSources:\n{evidence_text}",
                        },
                    ],
                    task_type="research",
                    requested_model=ctx.requested_model,
                    auto_select=ctx.auto_model_selection,
                    temperature=0.2,
                    max_tokens=700,
                )
                summary = res.get("content", "")
                model_used = res.get("model")
                fallback_used = bool(res.get("fallback_used"))
            except NvidiaAPIError as exc:
                assumptions.append(f"Research summarization used raw snippets ({exc.message}).")

        if not summary:
            if results:
                summary = f"Found {len(results)} web sources for '{query}'. Top result: {results[0]['title']} — {results[0]['snippet']}"
            else:
                summary = f"No live web results retrieved for '{query}'. Any answer relies on model knowledge rather than live sources."
                assumptions.append("No live web sources were available to verify current facts.")

        return AgentResult(
            agent_name=self.name,
            task_description=task_description,
            status="completed",
            model_used=model_used or "web-search-provider",
            fallback_used=fallback_used,
            summary=summary,
            verified_facts=verified_facts,
            assumptions=assumptions,
            sources=sources,
            artifacts={"query": query, "result_count": len(results)},
            duration_ms=self.elapsed_ms(start),
        )

    async def _generate_query(self, ctx: AgentContext, task_description: str) -> str:
        if settings.is_nvidia_configured:
            try:
                res = await nvidia_client.chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": "Convert the user request into a concise 3-8 word web search query. Return ONLY the query.",
                        },
                        {"role": "user", "content": ctx.user_message},
                    ],
                    task_type="fast",
                    auto_select=True,
                    temperature=0.1,
                    max_tokens=40,
                )
                q = res.get("content", "").strip().strip('"').strip("'")
                if 2 <= len(q) <= 120:
                    return q
            except Exception:
                pass
        return ctx.user_message[:100].strip()
