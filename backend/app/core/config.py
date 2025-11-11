
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


from typing import Optional


class Settings(BaseSettings):
    ENVIRONMENT: str = "dev"
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@db:5432/erp"
    SECRET_KEY: str = "change_me_super_secret"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 días
    ALGORITHM: str = "HS256"
    REDIS_URL: str = "redis://redis:6379/0"
    DEFAULT_ORG_NAME: str = "Demo SpA"
    RUT_EMISOR: str = "65.165.441-6"
    AI_PROVIDER: str = "none"
    AI_MODEL: str = "gpt-4o-mini"
    AI_API_KEY: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
