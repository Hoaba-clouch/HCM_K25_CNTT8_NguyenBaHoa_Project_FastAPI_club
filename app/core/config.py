from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Student Club Management API"
    app_env: str = "development"
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    database_url: str = "mysql+pymysql://club_user:club_password@localhost:3306/club_management?charset=utf8mb4"
    access_token_secret_key: str = Field(min_length=32)
    refresh_token_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    refresh_token_expire_days: int = Field(default=7, gt=0)
    attachment_upload_dir: str = "uploads"
    max_attachment_size_bytes: int = Field(default=5 * 1024 * 1024, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
