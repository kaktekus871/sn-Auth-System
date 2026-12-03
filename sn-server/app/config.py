from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    frontend_url: str = "http://localhost:4200"

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_from: str = "noreply@auth-system.local"
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = False
    smtp_use_tls: bool = False

    jwt_secret: str
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    verification_token_ttl_hours: int = 24
    resend_cooldown_seconds: int = 60

    cookie_secure: bool = False

    @field_validator("smtp_user", "smtp_password", mode="before")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None

    @field_validator("frontend_url")
    @classmethod
    def strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")


settings = Settings()
