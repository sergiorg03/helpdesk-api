from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables (.env file).

    All settings have sensible defaults except DATABASE_URL and SECRET_KEY
    which must be provided. Uses pydantic-settings for validation and type coercion.

    Attributes:
        database_url: PostgreSQL connection string (required).
        secret_key: JWT signing key (required, keep secret!).
        algorithm: JWT algorithm (default: HS256).
        access_token_expire_minutes: Token lifetime in minutes (default: 30).

        REDIS_URL: Redis connection for Celery broker/backend (default: localhost).
        SMTP_*: Email server configuration for notifications.
        TICKET_REMINDER_*: Celery Beat schedule for daily technician reminders.
    """

    database_url: str

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Email / SMTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False

    # Daily task check to notify technician
    TICKET_REMINDER_HOUR: int = 9
    TICKET_REMINDER_MINUTE: int = 0
    TICKET_REMINDER_TIMEZONE: str = "Europe/Madrid"
    TICKET_REMINDER_INTERVAL_HOURS: int = 24

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
