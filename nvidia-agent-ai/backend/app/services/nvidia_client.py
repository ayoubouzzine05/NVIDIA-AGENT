"""Async NVIDIA NIM OpenAI-compatible client with dynamic model discovery, routing, fallback, streaming, and tool calling."""
from __future__ import annotations

import json
import time
from typing import Any, AsyncGenerator, Optional

import httpx

from app.config import settings
from app.database import db
from app.models.schemas import ModelInfo, TaskType


# Known NVIDIA NIM fallback catalog (used when live discovery is unavailable or unauthenticated)
DEFAULT_CATALOG: list[ModelInfo] = [
    ModelInfo(
        id="meta/llama-3.1-70b-instruct",
        name="Llama 3.1 70B Instruct",
        provider="Meta / NVIDIA NIM",
        capabilities=["reasoning", "multilingual", "tools", "streaming"],
        recommended_for=["general", "planning", "research"],
        supports_tools=True,
        supports_vision=False,
        supports_streaming=True,
    ),
    ModelInfo(
        id="meta/llama-3.1-8b-instruct",
        name="Llama 3.1 8B Instruct",
        provider="Meta / NVIDIA NIM",
        capabilities=["fast", "multilingual", "tools", "streaming"],
        recommended_for=["fast", "tools"],
        supports_tools=True,
        supports_vision=False,
        supports_streaming=True,
    ),
    ModelInfo(
        id="qwen/qwen2.5-coder-32b-instruct",
        name="Qwen 2.5 Coder 32B Instruct",
        provider="Qwen / NVIDIA NIM",
        capabilities=["coding", "debugging", "streaming"],
        recommended_for=["coding"],
        supports_tools=True,
        supports_vision=False,
        supports_streaming=True,
    ),
    ModelInfo(
        id="meta/llama-3.2-90b-vision-instruct",
        name="Llama 3.2 90B Vision Instruct",
        provider="Meta / NVIDIA NIM",
        capabilities=["vision", "ocr", "reasoning", "streaming"],
        recommended_for=["vision"],
        supports_tools=False,
        supports_vision=True,
        supports_streaming=True,
    ),
    ModelInfo(
        id="mistralai/mistral-large-2-instruct",
        name="Mistral Large 2 Instruct",
        provider="Mistral / NVIDIA NIM",
        capabilities=["multilingual", "french", "arabic", "tools", "streaming"],
        recommended_for=["general", "research"],
        supports_tools=True,
        supports_vision=False,
        supports_streaming=True,
    ),
]


class NvidiaAPIError(Exception):
    """Structured error from NVIDIA NIM API."""

    def __init__(self, message: str, status_code: Optional[int] = None, retryable: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retryable = retryable


class NvidiaNIMClient:
    """Async client for NVIDIA NIM OpenAI-compatible endpoints."""

    def __init__(self) -> None:
        self._discovered_models: list[ModelInfo] = []
        self._last_discovery_ts: float = 0.0
        self._discovery_ttl: float = 300.0

    def get_base_url(self) -> str:
        return (db.get_setting("nvidia_base_url") or settings.nvidia_base_url).rstrip("/")

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {settings.nvidia_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def list_models(self, force_refresh: bool = False) -> list[ModelInfo]:
        """Discover models dynamically from NVIDIA NIM /models when configured, with curated fallback."""
        now = time.monotonic()
        if (
            not force_refresh
            and self._discovered_models
            and (now - self._last_discovery_ts) < self._discovery_ttl
        ):
            return self._discovered_models

        if not settings.is_nvidia_configured:
            return DEFAULT_CATALOG

        url = f"{self.get_base_url()}/models"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code == 200:
                    payload = resp.json()
                    raw_items = payload.get("data", []) if isinstance(payload, dict) else []
                    discovered: list[ModelInfo] = []
                    known_map = {m.id: m for m in DEFAULT_CATALOG}
                    for item in raw_items:
                        mid = item.get("id")
                        if not mid:
                            continue
                        if mid in known_map:
                            m = known_map[mid].model_copy(update={"is_discovered": True})
                            discovered.append(m)
                        else:
                            lower = mid.lower()
                            is_vision = "vision" in lower or "vl" in lower
                            is_coder = "coder" in lower or "code" in lower
                            caps = ["streaming"]
                            if is_vision:
                                caps.append("vision")
                            if is_coder:
                                caps.append("coding")
                            discovered.append(
                                ModelInfo(
                                    id=mid,
                                    name=mid.split("/")[-1],
                                    provider=item.get("owned_by", mid.split("/")[0] if "/" in mid else "NVIDIA NIM"),
                                    capabilities=caps,
                                    recommended_for=["vision"] if is_vision else (["coding"] if is_coder else ["general"]),
                                    supports_tools=not is_vision,
                                    supports_vision=is_vision,
                                    supports_streaming=True,
                                    is_discovered=True,
                                )
                            )
                    if discovered:
                        self._discovered_models = discovered
                        self._last_discovery_ts = now
                        return discovered
        except Exception:
            pass

        return DEFAULT_CATALOG

    async def select_model(
        self,
        task_type: TaskType = "general",
        requested_model: Optional[str] = None,
        auto_select: bool = True,
        require_vision: bool = False,
    ) -> list[str]:
        """Return ordered candidate model IDs [primary, fallback1, fallback2...] without hardcoding availability."""
        available = await self.list_models()
        available_ids = [m.id for m in available]

        candidates: list[str] = []
        if requested_model and not auto_select:
            candidates.append(requested_model)

        saved_default = db.get_setting("default_model") or settings.nvidia_default_model

        if require_vision:
            candidates.append(settings.nvidia_vision_model)
            for m in available:
                if m.supports_vision and m.id not in candidates:
                    candidates.append(m.id)
        elif auto_select:
            if task_type == "coding":
                candidates.append(settings.nvidia_coding_model)
            elif task_type == "fast":
                candidates.append(settings.nvidia_fast_model)
            elif task_type in ("planning", "research", "tools", "general"):
                candidates.append(saved_default)

            for m in available:
                if task_type in m.recommended_for and m.id not in candidates:
                    candidates.append(m.id)

        if saved_default not in candidates:
            candidates.append(saved_default)
        if settings.nvidia_fast_model not in candidates:
            candidates.append(settings.nvidia_fast_model)
        for mid in available_ids[:5]:
            if mid not in candidates:
                candidates.append(mid)

        return candidates

    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        task_type: TaskType = "general",
        requested_model: Optional[str] = None,
        auto_select: bool = True,
        require_vision: bool = False,
        tools: Optional[list[dict[str, Any]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 1400,
    ) -> dict[str, Any]:
        """Execute chat completion with automatic model fallback, rate-limit handling, and tool-call support."""
        if not settings.is_nvidia_configured:
            raise NvidiaAPIError(
                "NVIDIA_API_KEY is not configured on the backend.", status_code=401, retryable=False
            )

        candidates = await self.select_model(
            task_type=task_type,
            requested_model=requested_model,
            auto_select=auto_select,
            require_vision=require_vision,
        )
        url = f"{self.get_base_url()}/chat/completions"
        last_error: Optional[NvidiaAPIError] = None

        async with httpx.AsyncClient(timeout=settings.nvidia_timeout_seconds) as client:
            for idx, model_id in enumerate(candidates):
                body: dict[str, Any] = {
                    "model": model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                }
                if tools:
                    body["tools"] = tools
                    body["tool_choice"] = "auto"

                try:
                    resp = await client.post(url, headers=self._headers(), json=body)
                    if resp.status_code == 200:
                        data = resp.json()
                        choice = (data.get("choices") or [{}])[0]
                        msg = choice.get("message") or {}
                        return {
                            "content": msg.get("content") or "",
                            "tool_calls": msg.get("tool_calls") or [],
                            "model": data.get("model", model_id),
                            "fallback_used": idx > 0,
                            "usage": data.get("usage", {}),
                        }

                    if resp.status_code in (401, 403):
                        raise NvidiaAPIError(
                            "NVIDIA API authentication failed. Check NVIDIA_API_KEY.",
                            status_code=resp.status_code,
                            retryable=False,
                        )
                    if resp.status_code == 429:
                        last_error = NvidiaAPIError(
                            f"Rate limit reached on model {model_id}.",
                            status_code=429,
                            retryable=True,
                        )
                        continue
                    if resp.status_code in (400, 404, 422, 500, 502, 503, 504):
                        # If tools caused 400/422 on this model, retry without tools once
                        if tools and resp.status_code in (400, 422):
                            body.pop("tools", None)
                            body.pop("tool_choice", None)
                            retry_resp = await client.post(url, headers=self._headers(), json=body)
                            if retry_resp.status_code == 200:
                                data = retry_resp.json()
                                choice = (data.get("choices") or [{}])[0]
                                msg = choice.get("message") or {}
                                return {
                                    "content": msg.get("content") or "",
                                    "tool_calls": [],
                                    "model": data.get("model", model_id),
                                    "fallback_used": idx > 0,
                                    "usage": data.get("usage", {}),
                                }
                        last_error = NvidiaAPIError(
                            f"NVIDIA model {model_id} returned HTTP {resp.status_code}: {resp.text[:200]}",
                            status_code=resp.status_code,
                            retryable=True,
                        )
                        continue
                except httpx.TimeoutException:
                    last_error = NvidiaAPIError(
                        f"Request to NVIDIA model {model_id} timed out.",
                        status_code=504,
                        retryable=True,
                    )
                    continue
                except httpx.RequestError as exc:
                    last_error = NvidiaAPIError(
                        f"Network error contacting NVIDIA NIM: {exc}",
                        status_code=503,
                        retryable=True,
                    )
                    continue

        raise last_error or NvidiaAPIError("All candidate NVIDIA models failed.", status_code=503)

    async def chat_completion_stream(
        self,
        messages: list[dict[str, Any]],
        task_type: TaskType = "general",
        requested_model: Optional[str] = None,
        auto_select: bool = True,
        temperature: float = 0.3,
        max_tokens: int = 1400,
    ) -> AsyncGenerator[str, None]:
        """Stream text chunks from NVIDIA NIM SSE endpoint with fallback."""
        if not settings.is_nvidia_configured:
            raise NvidiaAPIError("NVIDIA_API_KEY is not configured on the backend.", status_code=401)

        candidates = await self.select_model(
            task_type=task_type, requested_model=requested_model, auto_select=auto_select
        )
        url = f"{self.get_base_url()}/chat/completions"

        async with httpx.AsyncClient(timeout=settings.nvidia_timeout_seconds) as client:
            for model_id in candidates:
                body = {
                    "model": model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                }
                try:
                    async with client.stream("POST", url, headers=self._headers(), json=body) as resp:
                        if resp.status_code != 200:
                            continue
                        async for line in resp.aiter_lines():
                            if not line or not line.startswith("data:"):
                                continue
                            payload_str = line[5:].strip()
                            if payload_str == "[DONE]":
                                return
                            try:
                                chunk = json.loads(payload_str)
                                delta = (chunk.get("choices") or [{}])[0].get("delta", {})
                                token = delta.get("content")
                                if token:
                                    yield token
                            except json.JSONDecodeError:
                                continue
                        return
                except Exception:
                    continue

        raise NvidiaAPIError("Streaming failed across all candidate NVIDIA models.", status_code=503)


nvidia_client = NvidiaNIMClient()
