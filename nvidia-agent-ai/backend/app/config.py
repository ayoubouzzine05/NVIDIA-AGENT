"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv_if_present() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_if_present()


def _default_storage_path(env_key: str, leaf: str) -> str:
    """Environment default for writable paths.

    Vercel (and similar serverless runtimes) mount the project read-only;
    only /tmp is writable. Use it automatically so SQLite and uploads work
    without extra configuration.
    """
    explicit = os.getenv(env_key)
    if explicit:
        return explicit
    if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return f"/tmp/data/{leaf}"
    return f"./data/{leaf}"


@dataclass
class Settings:
    nvidia_api_key: str = field(default_factory=lambda: os.getenv("NVIDIA_API_KEY", "").strip())
    nvidia_base_url: str = field(
        default_factory=lambda: os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    )
    nvidia_default_model: str = field(
        default_factory=lambda: os.getenv("NVIDIA_DEFAULT_MODEL", "meta/llama-3.1-70b-instruct")
    )
    nvidia_coding_model: str = field(
        default_factory=lambda: os.getenv("NVIDIA_CODING_MODEL", "qwen/qwen2.5-coder-32b-instruct")
    )
    nvidia_vision_model: str = field(
        default_factory=lambda: os.getenv("NVIDIA_VISION_MODEL", "meta/llama-3.2-90b-vision-instruct")
    )
    nvidia_fast_model: str = field(
        default_factory=lambda: os.getenv("NVIDIA_FAST_MODEL", "meta/llama-3.1-8b-instruct")
    )
    nvidia_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("NVIDIA_TIMEOUT_SECONDS", "45"))
    )

    app_api_token: str = field(
        default_factory=lambda: os.getenv("APP_API_TOKEN", "dev-local-token").strip()
    )
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
        ]
    )
    rate_limit_per_minute: int = field(
        default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    )

    database_path: str = field(
        default_factory=lambda: _default_storage_path("DATABASE_PATH", "nvidia_agent.db")
    )
    upload_dir: str = field(
        default_factory=lambda: _default_storage_path("UPLOAD_DIR", "uploads")
    )
    max_upload_size_mb: int = field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
    )

    web_search_provider: str = field(
        default_factory=lambda: os.getenv("WEB_SEARCH_PROVIDER", "duckduckgo").lower()
    )
    web_search_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("WEB_SEARCH_TIMEOUT_SECONDS", "10"))
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_nvidia_configured(self) -> bool:
        return bool(self.nvidia_api_key and self.nvidia_api_key != "nvapi-your-key-here")

    def masked_nvidia_key(self) -> str:
        if not self.is_nvidia_configured:
            return "not-configured"
        if len(self.nvidia_api_key) <= 10:
            return "***"
        return f"{self.nvidia_api_key[:6]}...{self.nvidia_api_key[-4:]}"


settings = Settings()
