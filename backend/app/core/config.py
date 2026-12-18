"""Application configuration and secret-safe settings inspection."""

import re
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "OpsTwin AI"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    log_level: str = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    allow_demo_seed: bool | None = None

    # Security
    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-change-me-before-production-32bytes",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    rate_limit_per_minute: int = 180

    # Database & Pooling
    database_url: str = "sqlite:///./opstwin_local.db"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle_seconds: int = 1800

    # AI Provider
    ai_provider: Literal["none", "gemini", "openai_compatible"] = "none"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    ai_request_timeout_seconds: int = 20
    ai_max_retries: int = 2

    # Lab Services (Allowlisted for simulation & controlled recovery)
    lab_allowlist_hosts: str = "127.0.0.1,localhost,lab-gateway,lab-worker,lab-db-service"
    lab_gateway_url: str = "http://127.0.0.1:9101"
    lab_worker_url: str = "http://127.0.0.1:9102"
    lab_db_service_url: str = "http://127.0.0.1:9103"
    simulation_max_duration_seconds: int = 180
    recovery_cooldown_seconds: int = 15

    # Monitoring & Anomaly Detection
    monitor_poll_interval_seconds: int = 5
    anomaly_min_samples: int = 12
    otel_service_name: str = "opstwin-backend"
    otel_exporter_otlp_endpoint: str = ""

    @field_validator("ai_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: str) -> str:
        return (value or "none").strip().lower()

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        # Never allow wildcard '*' alongside credentials; filter out '*' safely
        return [o for o in origins if o != "*"]

    def validate_production_security(self) -> None:
        if self.environment == "production":
            if "dev-only-insecure" in self.jwt_secret_key or "replace-with" in self.jwt_secret_key:
                raise RuntimeError("Refusing to start in production with default JWT_SECRET_KEY.")
            if "*" in self.cors_origins:
                raise RuntimeError("Refusing to start in production with wildcard CORS_ORIGINS.")

    @property
    def lab_allowlist(self) -> set[str]:
        return {h.strip().lower() for h in self.lab_allowlist_hosts.split(",") if h.strip()}

    @property
    def demo_seed_enabled(self) -> bool:
        if self.allow_demo_seed is not None:
            return self.allow_demo_seed
        return self.environment != "production"

    @property
    def ai_configured(self) -> bool:
        if self.ai_provider == "gemini":
            return bool(self.gemini_api_key.strip())
        if self.ai_provider == "openai_compatible":
            return bool(self.openai_api_key.strip())
        return False

    def safe_summary(self) -> dict[str, object]:
        """Return configuration state without ever exposing secrets."""
        return {
            "app_name": self.app_name,
            "environment": self.environment,
            "database_dialect": "postgresql" if "postgres" in self.database_url else "sqlite",
            "ai_provider": self.ai_provider,
            "ai_configured": self.ai_configured,
            "ai_model": (
                self.gemini_model
                if self.ai_provider == "gemini"
                else (self.openai_model if self.ai_provider == "openai_compatible" else "deterministic-rules-v1")
            ),
            "ai_timeout_seconds": self.ai_request_timeout_seconds,
            "ai_max_retries": self.ai_max_retries,
            "cors_origins": self.cors_origin_list,
            "lab_allowlist_hosts": sorted(self.lab_allowlist),
            "simulation_max_duration_seconds": self.simulation_max_duration_seconds,
            "recovery_cooldown_seconds": self.recovery_cooldown_seconds,
            "monitor_poll_interval_seconds": self.monitor_poll_interval_seconds,
            "anomaly_min_samples": self.anomaly_min_samples,
            "otel_enabled": bool(self.otel_exporter_otlp_endpoint.strip()),
        }


SECRET_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(sk-[0-9A-Za-z\-_]{16,})"),
    re.compile(r"(password\s*[=:]\s*)([^\s,;'\"]+)", re.IGNORECASE),
    re.compile(r"(postgresql(?:\+\w+)?://[^:\s]+:)([^@\s]+)(@)", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Mask tokens, API keys, and DSN passwords in text before logging or persistence."""
    if not text:
        return text
    masked = text
    masked = SECRET_PATTERNS[0].sub(r"\1[REDACTED]", masked)
    masked = SECRET_PATTERNS[1].sub("[REDACTED_GEMINI_KEY]", masked)
    masked = SECRET_PATTERNS[2].sub("[REDACTED_API_KEY]", masked)
    masked = SECRET_PATTERNS[3].sub(r"\1[REDACTED]", masked)
    masked = SECRET_PATTERNS[4].sub(r"\1[REDACTED]\3", masked)
    return masked


@lru_cache
def get_settings() -> Settings:
    return Settings()
