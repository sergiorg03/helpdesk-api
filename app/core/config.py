from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    database_url: str = Field(min_length=1)

    secret_key: str = Field(min_length=32)
    algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    # Login rate limiting
    login_max_attempts: int = Field(default=5, gt=0)
    login_window_seconds: int = Field(default=900, gt=0)

    # Password reset
    password_reset_token_expire_minutes: int = Field(default=15, gt=0)
    password_reset_max_attempts: int = Field(default=3, gt=0)
    password_reset_window_seconds: int = Field(default=3600, gt=0)
    password_reset_base_url: str = ""

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Email / SMTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False

    # Ticket reminders
    TICKET_REMINDER_HOUR: int = Field(default=9, ge=0, le=23)
    TICKET_REMINDER_MINUTE: int = Field(default=0, ge=0, le=59)
    TICKET_REMINDER_TIMEZONE: str = "Europe/Madrid"
    TICKET_REMINDER_INTERVAL_HOURS: int = Field(default=24, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
