"""Multi-agent system base types and shared execution context."""
from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from app.models.schemas import AgentStepRecord, LanguageCode, PendingDeviceAction


LANGUAGE_LABELS = {
    "darija": "Moroccan Darija (الدارجة المغربية - natural Moroccan Arabic, clear and helpful)",
    "ar": "Modern Standard Arabic (العربية الفصحى)",
    "fr": "French (Français)",
    "en": "English",
}


@dataclass
class AgentContext:
    conversation_id: str
    user_message: str
    language: LanguageCode = "darija"
    requested_model: Optional[str] = None
    auto_model_selection: bool = True
    use_web_search: bool = True
    use_memory: bool = True
    file_records: list[dict[str, Any]] = field(default_factory=list)
    memories: list[dict[str, Any]] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    approved_action_ids: list[str] = field(default_factory=list)
    plan_tasks: list[dict[str, str]] = field(default_factory=list)
    agent_outputs: dict[str, "AgentResult"] = field(default_factory=dict)
    pending_actions: list[PendingDeviceAction] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class AgentResult:
    agent_name: str
    task_description: str
    status: str = "completed"
    model_used: Optional[str] = None
    fallback_used: bool = False
    summary: str = ""
    verified_facts: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0
    error: Optional[str] = None

    def to_step_record(self) -> AgentStepRecord:
        return AgentStepRecord(
            step_id=f"step_{uuid.uuid4().hex[:8]}",
            agent_name=self.agent_name,  # type: ignore[arg-type]
            task_description=self.task_description,
            status=self.status,  # type: ignore[arg-type]
            model_used=self.model_used,
            output_summary=self.summary[:1200],
            verified_facts=self.verified_facts[:10],
            assumptions=self.assumptions[:10],
            sources=self.sources[:10],
            duration_ms=self.duration_ms,
            error=self.error,
        )


class BaseAgent(ABC):
    """Abstract specialized agent."""

    name: str = "Base"

    @abstractmethod
    async def run(self, ctx: AgentContext, task_description: str) -> AgentResult:
        """Execute this agent's assigned task and return structured AgentResult."""

    @staticmethod
    def elapsed_ms(start_ts: float) -> int:
        return max(1, int((time.monotonic() - start_ts) * 1000))
