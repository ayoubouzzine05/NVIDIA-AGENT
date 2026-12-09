"""Multi-Agent Orchestrator coordinating Planner, Research, Coding, Tools, and Supervisor agents."""
from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator

from app.agents.base import AgentContext, AgentResult
from app.agents.coding import CodingAgent
from app.agents.planner import PlannerAgent
from app.agents.research import ResearchAgent
from app.agents.supervisor import SupervisorAgent
from app.agents.tools_agent import ToolsAgent
from app.database import db
from app.models.schemas import AgentStepRecord, ChatRequest, ChatResponse
from app.services.memory_service import memory_service


class MultiAgentOrchestrator:
    """Executes real multi-agent delegation, error isolation, and synthesis."""

    def __init__(self) -> None:
        self.planner = PlannerAgent()
        self.research = ResearchAgent()
        self.coding = CodingAgent()
        self.tools = ToolsAgent()
        self.supervisor = SupervisorAgent()

    def _build_context(self, req: ChatRequest) -> AgentContext:
        conv_id = db.ensure_conversation(req.conversation_id, req.message, req.language)
        history = db.get_conversation_messages(conv_id, limit=20)
        file_records = []
        for fid in req.file_ids:
            rec = db.get_file_record(fid)
            if rec:
                file_records.append(rec)

        memories = (
            memory_service.retrieve_relevant(req.message, limit=6)
            if (req.use_memory and memory_service.is_enabled())
            else []
        )

        return AgentContext(
            conversation_id=conv_id,
            user_message=req.message,
            language=req.language,
            requested_model=req.model_id,
            auto_model_selection=req.auto_model_selection,
            use_web_search=req.use_web_search,
            use_memory=req.use_memory,
            file_records=file_records,
            memories=memories,
            history=history,
            approved_action_ids=req.approved_action_ids,
        )

    async def run(self, req: ChatRequest) -> ChatResponse:
        ctx = self._build_context(req)
        db.add_message(ctx.conversation_id, "user", req.message)

        steps: list[AgentStepRecord] = []

        # 1. Planner Agent
        plan_result = await self.planner.run(ctx, "Analyze request and assign specialized agents.")
        steps.append(plan_result.to_step_record())

        # 2. Execute delegated specialized agents concurrently
        agent_map = {
            "Research": self.research,
            "Coding": self.coding,
            "Tools": self.tools,
        }

        coros = []
        delegated_names = []
        for item in ctx.plan_tasks:
            agent_name = item.get("agent", "")
            task_desc = item.get("task", "")
            agent = agent_map.get(agent_name)
            if agent and agent_name not in delegated_names:
                delegated_names.append(agent_name)
                coros.append(self._run_safe(agent, ctx, task_desc))

        if coros:
            results = await asyncio.gather(*coros)
            for res in results:
                ctx.agent_outputs[res.agent_name] = res
                steps.append(res.to_step_record())

        # 3. Supervisor Agent
        sup_result = await self.supervisor.run(
            ctx, "Review agent outputs, detect conflicts, and synthesize final response."
        )
        steps.append(sup_result.to_step_record())

        memories_saved: list[str] = []
        tools_out = ctx.agent_outputs.get("Tools")
        if tools_out:
            memories_saved = tools_out.artifacts.get("memories_saved", [])

        step_dicts = [s.model_dump() for s in steps]
        msg_id = db.add_message(
            conversation_id=ctx.conversation_id,
            role="assistant",
            content=sup_result.summary,
            model_used=sup_result.model_used,
            agent_steps=step_dicts,
            sources=sup_result.sources,
        )
        db.save_agent_run(
            conversation_id=ctx.conversation_id,
            user_message=req.message,
            steps=step_dicts,
            status="awaiting_approval" if ctx.pending_actions else "completed",
        )

        return ChatResponse(
            conversation_id=ctx.conversation_id,
            message_id=msg_id,
            reply=sup_result.summary,
            language=req.language,
            model_used=sup_result.model_used or "local-supervisor-fallback",
            fallback_used=sup_result.fallback_used,
            agent_steps=steps,
            sources=sup_result.sources,
            memories_saved=memories_saved,
            pending_actions=ctx.pending_actions,
            warnings=ctx.warnings,
        )

    async def run_stream(self, req: ChatRequest) -> AsyncGenerator[str, None]:
        """Yield SSE events: agent_step updates followed by response tokens and final payload."""
        ctx = self._build_context(req)
        db.add_message(ctx.conversation_id, "user", req.message)
        steps: list[AgentStepRecord] = []

        plan_result = await self.planner.run(ctx, "Analyze request and assign specialized agents.")
        plan_step = plan_result.to_step_record()
        steps.append(plan_step)
        yield f"data: {json.dumps({'type': 'agent_step', 'step': plan_step.model_dump()}, ensure_ascii=False)}\n\n"

        agent_map = {"Research": self.research, "Coding": self.coding, "Tools": self.tools}
        seen: set[str] = set()
        for item in ctx.plan_tasks:
            agent_name = item.get("agent", "")
            task_desc = item.get("task", "")
            agent = agent_map.get(agent_name)
            if agent and agent_name not in seen:
                seen.add(agent_name)
                res = await self._run_safe(agent, ctx, task_desc)
                ctx.agent_outputs[res.agent_name] = res
                step_rec = res.to_step_record()
                steps.append(step_rec)
                yield f"data: {json.dumps({'type': 'agent_step', 'step': step_rec.model_dump()}, ensure_ascii=False)}\n\n"

        sup_result = await self.supervisor.run(
            ctx, "Review agent outputs, detect conflicts, and synthesize final response."
        )
        sup_step = sup_result.to_step_record()
        steps.append(sup_step)
        yield f"data: {json.dumps({'type': 'agent_step', 'step': sup_step.model_dump()}, ensure_ascii=False)}\n\n"

        # Stream reply in clean chunks so mobile UI renders progressively
        reply = sup_result.summary
        chunk_size = 24
        for idx in range(0, len(reply), chunk_size):
            yield f"data: {json.dumps({'type': 'token', 'content': reply[idx:idx + chunk_size]}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.01)

        step_dicts = [s.model_dump() for s in steps]
        msg_id = db.add_message(
            conversation_id=ctx.conversation_id,
            role="assistant",
            content=reply,
            model_used=sup_result.model_used,
            agent_steps=step_dicts,
            sources=sup_result.sources,
        )
        db.save_agent_run(
            conversation_id=ctx.conversation_id,
            user_message=req.message,
            steps=step_dicts,
            status="awaiting_approval" if ctx.pending_actions else "completed",
        )

        final_payload = {
            "type": "done",
            "response": ChatResponse(
                conversation_id=ctx.conversation_id,
                message_id=msg_id,
                reply=reply,
                language=req.language,
                model_used=sup_result.model_used or "local-supervisor-fallback",
                fallback_used=sup_result.fallback_used,
                agent_steps=steps,
                sources=sup_result.sources,
                memories_saved=(
                    ctx.agent_outputs["Tools"].artifacts.get("memories_saved", [])
                    if "Tools" in ctx.agent_outputs
                    else []
                ),
                pending_actions=ctx.pending_actions,
                warnings=ctx.warnings,
            ).model_dump(),
        }
        yield f"data: {json.dumps(final_payload, ensure_ascii=False)}\n\n"

    @staticmethod
    async def _run_safe(agent: Any, ctx: AgentContext, task_desc: str) -> AgentResult:
        try:
            return await agent.run(ctx, task_desc)
        except Exception as exc:
            return AgentResult(
                agent_name=agent.name,
                task_description=task_desc,
                status="failed",
                summary=f"{agent.name} Agent encountered an error.",
                error=str(exc),
                duration_ms=1,
            )


orchestrator = MultiAgentOrchestrator()
