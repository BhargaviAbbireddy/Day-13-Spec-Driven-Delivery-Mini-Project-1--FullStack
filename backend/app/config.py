from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Support Ticket & SLA Tracking API"
    environment: str = "development"
    database_url: str = f"sqlite:///{(BASE_DIR / 'tickets.db').as_posix()}"
    jwt_secret_key: str = "dev-only-change-me-in-production-32bytes!"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def validate_runtime_secrets(self) -> None:
        if self.environment.lower() == "production" and "dev-only" in self.jwt_secret_key:
            raise RuntimeError("JWT_SECRET_KEY must be set via environment in production.")


settings = Settings()
