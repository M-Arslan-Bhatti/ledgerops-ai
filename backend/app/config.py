from functools import lru_cache
import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LedgerOps AI"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"
    database_url: str = (
        "sqlite:////tmp/ledgerops.db"
        if os.getenv("VERCEL")
        else "sqlite:///./ledgerops.db"
    )
    upload_dir: Path = Path("/tmp/uploads") if os.getenv("VERCEL") else Path("./data/uploads")
    max_upload_mb: int = 15

    openai_api_key: str | None = None
    azure_document_intelligence_endpoint: str | None = None
    azure_document_intelligence_key: str | None = None
    aws_region: str = "eu-west-2"
    aws_s3_bucket: str | None = None

    odoo_url: str | None = None
    odoo_database: str | None = None
    odoo_username: str | None = None
    odoo_api_key: str | None = None
    odoo_mock: bool = True

    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    mongodb_uri: str | None = None
    redis_url: str | None = None
    n8n_webhook_url: str | None = None
    resend_api_key: str | None = None
    sentry_dsn: str | None = None

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
