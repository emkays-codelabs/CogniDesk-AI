import json
from functools import lru_cache
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit, urlunsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

REDACTED = "***"


def redact_url(url: str) -> str:
    """Mask the password in a connection URL, keeping user and host for diagnostics."""
    parts = urlsplit(url)
    if parts.password is None:
        return url
    host = parts.netloc.rpartition("@")[2]
    return urlunsplit(parts._replace(netloc=f"{parts.username or ''}:{REDACTED}@{host}"))


class Settings(BaseSettings):
    """Process configuration; the variables are listed in CLAUDE.md section 10.1 (values: .env)."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # Runtime
    demo_mode: bool = True
    environment: str = "development"
    # NoDecode: pydantic-settings would otherwise demand JSON for a list; we accept "a,b".
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    # Auth
    jwt_secret: SecretStr = SecretStr("change-me-demo-only")

    # Storage
    database_url: str = "postgresql+asyncpg://cognidesk:cognidesk-local@localhost:5432/cognidesk"
    redis_url: str = "redis://localhost:6379/0"

    # LLM and embeddings
    llm_provider: str = "fake"
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = ""
    llm_base_url: str = ""
    # Tier models for the Euron router (P9-9); each falls back to llm_model, then the tier default.
    llm_model_fast: str = ""
    llm_model_smart: str = ""
    llm_model_reasoning: str = ""
    # Verified prices only: JSON {"model": [usd_per_million_input, usd_per_million_output]}.
    # Empty means unknown, and a call is then reported as cost unavailable, never as zero.
    llm_pricing: str = ""
    embedding_provider: str = "fake"
    embedding_model: str = ""
    embedding_base_url: str = ""  # P9-10: empty falls back to llm_base_url
    embedding_dimensions: int = 384

    # Vector store
    vector_store: Literal["memory", "pgvector"] = "memory"

    # Policy and limits
    approval_required_for_refunds: bool = True
    max_refund_without_approval: float = 0
    tool_timeout_seconds: float = 30
    document_storage_path: str = "./data/documents"
    # local keeps uploads under the path above; s3 keeps them in DOCUMENT_BUCKET.
    document_storage: Literal["local", "s3"] = "local"
    document_bucket: str = ""
    max_upload_mb: int = 10
    # FR-24: minutes an approval may wait before it expires and the run escalates.
    approval_timeout_minutes: int = 1440
    # inprocess: the API runs workflows itself (tests, demo).
    # queue: it queues them in Redis for the separate `python -m app.worker` process.
    worker_mode: Literal["inprocess", "queue"] = "inprocess"
    rate_limit_per_minute: int = 120
    # Load balancers in front of the app (0 = none, the socket peer is the client). Behind one AWS
    # Application Load Balancer set 1: the client is the last X-Forwarded-For entry it appended.
    trusted_proxy_hops: int = Field(default=0, ge=0, le=5)
    # True: each process migrates the database at startup (local, Docker, tests). False: it only
    # checks that the schema is current and refuses to start otherwise; the cloud migrates once,
    # from the pipeline, with `python -m app.migrate`.
    run_migrations: bool = True
    sample_data_dir: str = "./sample_data"

    # Observability
    langchain_tracing_v2: bool = False
    langchain_api_key: SecretStr = SecretStr("")
    langchain_project: str = "cognidesk-support"

    @property
    def effective_jwt_secret(self) -> str:
        """The key tokens are signed and checked with."""
        return self.jwt_secret.get_secret_value()

    @model_validator(mode="after")
    def _safe_outside_development(self) -> "Settings":
        # Only these may use demo login and a throwaway secret. Any other name (dev, staging,
        # prod) is a deployed environment: a typo or a new name fails safe rather than open.
        if self.environment.lower() in {"development", "local", "test"}:
            return self
        if self.demo_mode:
            raise ValueError("DEMO_MODE must be false here: demo login needs no password")
        secret = self.effective_jwt_secret
        if len(secret) < 32 or secret.startswith("change-me"):
            raise ValueError("set JWT_SECRET to a random value of at least 32 characters")
        return self

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        value = value.strip()
        if value.startswith("["):
            return json.loads(value)
        return [origin.strip() for origin in value.split(",") if origin.strip()]

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        """Redacted view, safe to log or return. Connection code reads attributes, not this."""
        data = super().model_dump(**kwargs)
        for name, value in data.items():
            if isinstance(value, SecretStr):
                data[name] = REDACTED if value.get_secret_value() else ""
            elif name.endswith("_url") and isinstance(value, str):
                data[name] = redact_url(value)
        return data


@lru_cache
def get_settings() -> Settings:
    return Settings()
