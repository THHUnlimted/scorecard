"""Application configuration loaded from environment variables."""

from functools import cached_property

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://scorecard:scorecard_dev@localhost:5432/scorecard"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Field-level encryption (AES-256 key, base64-encoded)
    field_encryption_key: str = ""

    # Gotenberg (DOCX-to-PDF)
    gotenberg_url: str = "http://localhost:3001"

    # Letter storage
    letter_storage_path: str = "./storage/letters/"

    # Anthropic AI
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5-20250514"

    # Clerk JWT verification (Step 3a)
    clerk_jwks_url: str = ""
    clerk_issuer: str = ""

    # CORS
    cors_origins: str = "http://localhost:3000"

    # Gap detection (Step 2e)
    gap_fuzzy_match_threshold: int = 85
    gap_balance_tolerance_pct: float = 10.0

    # Novu — notification infrastructure (Phase 4, Step 4e)
    novu_api_key: str = ""
    novu_app_id: str = ""

    # Admin access (Phase 4+ — comma-separated Clerk user IDs)
    admin_user_ids: str = ""

    # Credit report upload
    max_upload_size_mb: int = 20

    # App
    app_env: str = "development"
    debug: bool = False
    allow_dev_auth: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @cached_property
    def admin_user_id_set(self) -> set[str]:
        return {uid.strip() for uid in self.admin_user_ids.split(",") if uid.strip()}


settings = Settings()
