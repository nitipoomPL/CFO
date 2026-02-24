"""
AI CFO - Configuration Management
"""
from functools import lru_cache
from typing import Literal
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql+psycopg://aicfo:aicfo_secret@localhost:5432/aicfo"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Security
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # Password Reset
    password_reset_expire_hours: int = 24
    
    # Storage
    storage_backend: Literal["local", "s3"] = "local"
    upload_dir: str = "uploads"
    s3_bucket: str | None = None
    s3_region: str | None = None
    
    # LINE Bot (deferred)
    line_channel_secret: str | None = None
    line_channel_access_token: str | None = None
    
    # n8n Webhook (stub)
    n8n_webhook_url: str | None = None
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    # App Info
    app_name: str = "AI CFO"
    app_version: str = "1.0.0"
    debug: bool = False
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # Allow extra env variables


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
