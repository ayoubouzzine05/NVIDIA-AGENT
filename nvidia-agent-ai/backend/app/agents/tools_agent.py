"""Tools Agent: processes uploaded files/images, updates memory, and proposes permission-gated Android actions."""
from __future__ import annotations

import json
import re
import time
import uuid
from typing import Any

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.config import settings
from app.models.schemas import PendingDeviceAction
from app.services.file_processor import file_processor
from app.services.memory_service import memory_service
from app.services.nvidia_client import NvidiaAPIError, nvidia_client

_URL_RE = re.compile(r"https?://[^\s<>\"']+")

DEVICE_TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "propose_open_url",
            "description": "Propose opening a website URL on the user's Android device (requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}, "title": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_open_app",
            "description": "Propose opening an installed Android application by package or app name (requires confirmation).",
            "parameters": {
                "type": "object",
                "properties": {"app_name": {"type": "string"}, "package_name": {"type": "string"}},
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_create_reminder",
            "description": "Propose creating a reminder on the user's Android device (requires confirmation).",
            "parameters": {
                "type": "object",
                "properties": {"title": {"type": "string"}, "notes": {"type": "string"}},
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_share_text",
            "description": "Propose sharing text via Android share sheet (requires confirmation).",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    },
]


class ToolsAgent(BaseAgent):
    name = "Tools"

    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        start = time.monotonic()
        verified_facts: list[str] = []
        assumptions: list[str] = []
        memories_saved: list[str] = []
        model_used = None
        fallback_used = False
        file_analyses: list[str] = []

        # 1. Save explicit user memories when memory is enabled
        if ctx.use_memory and memory_service.is_enabled():
            for content, category, importance in memory_service.extract_candidate_memories(ctx.user_message):
                saved = memory_service.save_memory(content=content, category=category, importance=importance)
                if saved:
                    memories_saved.append(saved["content"])
                    verified_facts.append(f"Saved memory: {saved['content'][:120]}")

        # 2. Process attached files (documents & images)
        for rec in ctx.file_records:
            name = rec.get("original_name", "file")
            if rec.get("is_image"):
                data_uri = file_processor.get_image_data_uri(rec)
                if data_uri and settings.is_nvidia_configured:
                    try:
                        vis_res = await nvidia_client.chat_completion(
                            messages=[
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": f"Analyze this image for the user request: {ctx.user_message}"},
                                        {"type": "image_url", "image_url": {"url": data_uri}},
                                    ],
                                }
                            ],
                            task_type="vision",
                            require_vision=True,
                            auto_select=True,
                            max_tokens=600,
                        )
                        analysis = vis_res.get("content", "")
                        model_used = vis_res.get("model")
                        fallback_used = bool(vis_res.get("fallback_used"))
                        file_analyses.append(f"Image '{name}' vision analysis: {analysis}")
                        verified_facts.append(f"Analyzed image '{name}' using vision model {model_used}.")
                    except NvidiaAPIError as exc:
                        meta = rec.get("extracted_text", "")
                        file_analyses.append(f"Image '{name}' metadata only ({exc.message}): {meta}")
                        assumptions.append(f"Vision model unavailable for '{name}'; fell back to image metadata.")
                else:
                    file_analyses.append(f"Image '{name}': {rec.get('extracted_text', '')}")
                    verified_facts.append(f"Loaded image metadata for '{name}'.")
            else:
                extracted = rec.get("extracted_text", "")
                file_analyses.append(f"Document '{name}' ({rec.get('size_bytes', 0)} bytes):\n{extracted[:3500]}")
                verified_facts.append(f"Extracted {len(extracted)} chars from '{name}'.")

        # 3. Detect / propose Android device actions via NVIDIA tool calling or deterministic fallback
        proposed_actions: list[PendingDeviceAction] = []
        if settings.is_nvidia_configured and self._looks_like_device_action(ctx.user_message):
            try:
                tool_res = await nvidia_client.chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": "If the user wants an Android device action (open URL, open app, reminder, share), call the matching tool. Otherwise reply briefly.",
                        },
                        {"role": "user", "content": ctx.user_message},
                    ],
                    task_type="tools",
                    requested_model=ctx.requested_model,
                    auto_select=ctx.auto_model_selection,
                    tools=DEVICE_TOOLS_SPEC,
                    temperature=0.1,
                    max_tokens=300,
                )
                model_used = model_used or tool_res.get("model")
                for tc in tool_res.get("tool_calls", []):
                    action = self._tool_call_to_action(tc)
                    if action:
                        proposed_actions.append(action)
            except NvidiaAPIError:
                pass

        if not proposed_actions:
            proposed_actions.extend(self._heuristic_actions(ctx.user_message))

        for act in proposed_actions:
            ctx.pending_actions.append(act)
            verified_facts.append(f"Prepared confirmation-gated Android action: {act.title}")

        summary_parts = []
        if file_analyses:
            summary_parts.append("\n\n".join(file_analyses))
        if memories_saved:
            summary_parts.append(f"Saved {len(memories_saved)} memory item(s).")
        if proposed_actions:
            summary_parts.append(
                f"Prepared {len(proposed_actions)} Android action(s) awaiting user confirmation: "
                + ", ".join(a.title for a in proposed_actions)
            )
        if not summary_parts:
            summary_parts.append("No external tool or file actions required.")

        return AgentResult(
            agent_name=self.name,
            task_description=task_description,
            status="awaiting_approval" if proposed_actions else "completed",
            model_used=model_used or "local-tools-engine",
            fallback_used=fallback_used,
            summary="\n\n".join(summary_parts),
            verified_facts=verified_facts,
            assumptions=assumptions,
            artifacts={"memories_saved": memories_saved, "file_analyses": file_analyses},
            duration_ms=self.elapsed_ms(start),
        )

    @staticmethod
    def _looks_like_device_action(msg: str) -> bool:
        lower = msg.lower()
        return any(
            k in lower
            for k in ("open ", "افتح", "ouvrir", "reminder", "تذكير", "rappel", "share", "بارطاجي", "http://", "https://")
        )

    @staticmethod
    def _tool_call_to_action(tc: dict[str, Any]) -> PendingDeviceAction | None:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except Exception:
            args = {}
        aid = f"act_{uuid.uuid4().hex[:8]}"
        if name == "propose_open_url" and args.get("url"):
            return PendingDeviceAction(
                action_id=aid,
                action_type="open_url",
                title=f"Open website: {args.get('title') or args['url']}",
                description=f"Open {args['url']} in Android browser.",
                payload={"url": args["url"]},
            )
        if name == "propose_open_app" and args.get("app_name"):
            return PendingDeviceAction(
                action_id=aid,
                action_type="open_app",
                title=f"Open app: {args['app_name']}",
                description=f"Launch {args['app_name']} on Android.",
                payload={"app_name": args["app_name"], "package_name": args.get("package_name", "")},
            )
        if name == "propose_create_reminder" and args.get("title"):
            return PendingDeviceAction(
                action_id=aid,
                action_type="create_reminder",
                title=f"Create reminder: {args['title']}",
                description="Open Android reminder/calendar intent with these details.",
                payload={"title": args["title"], "notes": args.get("notes", "")},
            )
        if name == "propose_share_text" and args.get("text"):
            return PendingDeviceAction(
                action_id=aid,
                action_type="share_text",
                title="Share text",
                description="Open Android share sheet.",
                payload={"text": args["text"]},
            )
        return None

    @staticmethod
    def _heuristic_actions(msg: str) -> list[PendingDeviceAction]:
        actions: list[PendingDeviceAction] = []
        urls = _URL_RE.findall(msg)
        lower = msg.lower()
        if urls and any(k in lower for k in ("open", "افتح", "ouvrir", "visit")):
            actions.append(
                PendingDeviceAction(
                    action_id=f"act_{uuid.uuid4().hex[:8]}",
                    action_type="open_url",
                    title=f"Open {urls[0]}",
                    description=f"Open {urls[0]} in your browser.",
                    payload={"url": urls[0]},
                )
            )
        if any(k in lower for k in ("create reminder", "remind me", "دير ليا تذكير", "فكرني", "rappelle-moi")):
            actions.append(
                PendingDeviceAction(
                    action_id=f"act_{uuid.uuid4().hex[:8]}",
                    action_type="create_reminder",
                    title="Create Android reminder",
                    description=f"Create reminder: {msg[:100]}",
                    payload={"title": msg[:120], "notes": "Created by NVIDIA Agent AI"},
                )
            )
        return actions
