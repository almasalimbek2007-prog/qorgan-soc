"""Application settings loaded from environment variables (never hard-coded secrets)."""
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_WEAK_SECRETS = {"", "changeme", "secret", "replace-with-at-least-32-random-characters"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "QORǴAN SOC"
    environment: str = "development"
    database_url: str = Field(..., description="SQLAlchemy URL, e.g. postgresql+psycopg://...")
    jwt_secret_key: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(30, ge=1, le=24 * 60)
    max_failed_logins: int = Field(5, ge=1, le=100)
    lockout_minutes: int = Field(15, ge=1, le=24 * 60)
    cors_origins: str = "http://localhost:5173"

    # Log ingestion: collectors / Wazuh integration authenticate with this key (X-API-Key).
    # Empty = key-based ingestion disabled (only logged-in analysts can ingest).
    ingest_api_key: str = Field("", max_length=256)

    # Detection engine thresholds
    timezone: str = "Asia/Almaty"
    brute_force_threshold: int = Field(10, ge=2)
    brute_force_window_minutes: int = Field(5, ge=1)
    spray_user_threshold: int = Field(5, ge=2)
    spray_window_minutes: int = Field(10, ge=1)
    account_targeted_threshold: int = Field(5, ge=2)
    compromise_failure_threshold: int = Field(5, ge=1)
    off_hours_start: int = Field(0, ge=0, le=23)
    off_hours_end: int = Field(6, ge=0, le=24)

    # Telegram alert notifications. The token is a secret: set it only as an environment variable.
    telegram_bot_token: str = Field("", max_length=128)
    # Public base URL used for links in notifications, e.g. https://qorgan-soc.onrender.com
    public_url: str = Field("", max_length=255)

    # Single-container deployment: serve the built React app from this directory (empty = API only)
    static_dir: str = ""

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, v: str) -> str:
        """Hosting providers give postgres:// or postgresql:// URLs; SQLAlchemy needs the psycopg driver."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @field_validator("jwt_secret_key")
    @classmethod
    def _reject_weak_secret(cls, v: str) -> str:
        if v.strip().lower() in _WEAK_SECRETS or v.startswith("replace-with"):
            raise ValueError("JWT_SECRET_KEY is a placeholder; generate a random secret")
        return v

    @field_validator("ingest_api_key")
    @classmethod
    def _ingest_key_strength(cls, v: str) -> str:
        if v and (len(v) < 32 or v.startswith("replace-with")):
            raise ValueError("INGEST_API_KEY must be empty or at least 32 characters")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
