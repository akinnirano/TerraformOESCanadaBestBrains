from functools import lru_cache

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OESCanada Education Forest API"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    mysql_url: str = "mysql+pymysql://oes:oes_password@localhost:3306/oescanada"
    mysql_pool_size: int = 10
    mysql_max_overflow: int = 20
    mysql_pool_recycle_seconds: int = 280
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "oes_password"
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60

    anthropic_api_key: str | None = None
    claude_model: str = "claude-3-5-sonnet-latest"
    oes_question_base_url: AnyHttpUrl | str = "https://applications.oes.com.ng/OESWebApp/"
    request_timeout_seconds: float = 8.0
    qdrant_url: str | None = None
    unity_webgl_url: str = "/unity/index.html"
    stripe_secret_key: str | None = None
    stripe_publishable_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_currency: str = "cad"
    stripe_success_url: str | None = None
    stripe_cancel_url: str | None = None
    platform_name: str = "OESCanada Education Forest Metaverse"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
