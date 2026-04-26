from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=True)

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://predmarket:predmarket@postgres:5432/predmarket"
    REDIS_URL: str = "redis://redis:6379/0"

    # Auth
    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # Chain
    POLYGON_RPC_URL: str = "https://rpc-amoy.polygon.technology"
    POLYGON_CHAIN_ID: int = 80002
    ADMIN_WALLET_ADDRESS: str = ""
    ADMIN_PRIVATE_KEY: str = ""
    VAULT_FACTORY_ADDRESS: str = ""
    USDC_TESTNET_ADDRESS: str = ""

    # Environment
    ENV: Literal["dev", "staging", "prod"] = "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
