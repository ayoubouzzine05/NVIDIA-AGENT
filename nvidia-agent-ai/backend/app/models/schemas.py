"""Pydantic request and response schemas."""
from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


LanguageCode = Literal["darija", "ar", "fr", "en"]
TaskType = Literal["general", "planning", "research", "coding", "vision", "tools", "fast"]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=16000)
    conversation_id: Optional[str] = None
    language: LanguageCode = "darija"
    model_id: Optional[str] = None
    auto_model_selection: bool = True
    file_ids: list[str] = Field(default_factory=list)
    use_web_search: bool = True
    use_memory: bool = True
    approved_action_ids: list[str] = Field(default_factory=list)


class AgentStepRecord(BaseModel):
    step_id: str
    agent_name: Literal["Planner", "Research", "Coding", "Tools", "Supervisor"]
    task_description: str
    status: Literal["pending", "running", "completed", "failed", "skipped", "awaiting_approval"]
    model_used: Optional[str] = None
    output_summary: str = ""
    verified_facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    sources: list[dict[str, str]] = Field(default_factory=list)
    duration_ms: int = 0
    error: Optional[str] = None


class PendingDeviceAction(BaseModel):
    action_id: str
    action_type: Literal["open_url", "open_app", "share_text", "create_reminder", "delete_file"]
    title: str
    description: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = True


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply: str
    language: LanguageCode
    model_used: str
    fallback_used: bool = False
    agent_steps: list[AgentStepRecord] = Field(default_factory=list)
    sources: list[dict[str, str]] = Field(default_factory=list)
    memories_saved: list[str] = Field(default_factory=list)
    pending_actions: list[PendingDeviceAction] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class MemoryCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    category: str = Field(default="general", max_length=64)
    importance: int = Field(default=3, ge=1, le=5)


class MemoryItem(BaseModel):
    id: str
    content: str
    category: str
    importance: int
    created_at: str


class SettingsUpdate(BaseModel):
    nvidia_base_url: Optional[str] = None
    default_model: Optional[str] = None
    auto_model_selection: Optional[bool] = None
    default_language: Optional[LanguageCode] = None
    memory_enabled: Optional[bool] = None
    web_search_enabled: Optional[bool] = None


class SettingsResponse(BaseModel):
    nvidia_configured: bool
    nvidia_key_preview: str
    nvidia_base_url: str
    default_model: str
    auto_model_selection: bool
    default_language: LanguageCode
    memory_enabled: bool
    web_search_enabled: bool
    web_search_provider: str
    database_engine: str = "sqlite"


class ModelInfo(BaseModel):
    id: str
    name: str
    provider: str
    capabilities: list[str] = Field(default_factory=list)
    recommended_for: list[str] = Field(default_factory=list)
    supports_tools: bool = False
    supports_vision: bool = False
    supports_streaming: bool = True
    is_discovered: bool = False


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=5, ge=1, le=10)
