"""Configuration management using pydantic settings."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # Database
    database_url: str = "postgresql://twap_user:twap_password@localhost:5432/hyperliquid_twaps"

    # AWS Configuration
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_title: str = "Hyperliquid TWAP Indexer API"
    api_version: str = "1.0.0"

    # Scheduler Configuration
    cron_enabled: bool = True
    cron_schedule: str = "0 2 * * *"  # 2 AM daily

    # Data Fetching Configuration
    s3_bucket_name: str = "hl-mainnet-node-data"
    s3_bucket_path: str = "node_fills_by_block"
    backfill_days: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
