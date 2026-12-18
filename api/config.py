"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings for the Product Label Analyzer API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./local_dev.db"
    database_url_unpooled: str = ""
    blob_read_write_token: str = ""
    jwt_secret: str = "dev-insecure-secret-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days
    frontend_origin: str = "http://localhost:3000"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    environment: str = "development"
    max_upload_bytes: int = 4 * 1024 * 1024  # 4 MB (< Vercel 4.5 MB limit)
    rate_limit_scans_per_hour: int = 30
    rate_limit_auth_per_15m: int = 20
    rate_limit_ocr_per_hour: int = 40
    rate_limit_barcode_per_hour: int = 120
    rate_limit_ai_per_hour: int = 60

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    def validate_production_secrets(self) -> None:
        if self.is_production and (
            len(self.jwt_secret) < 32 or self.jwt_secret.startswith("dev-insecure-secret")
        ):
            raise RuntimeError(
                "Insecure JWT_SECRET in production. Set a strong random secret (>=32 chars)."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
