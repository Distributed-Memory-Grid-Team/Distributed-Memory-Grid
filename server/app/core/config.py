from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Distributed Memory Grid"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "Distributed Memory Grid for Real-Time LLM Inference"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # API
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Security
    SECRET_KEY: str = "change-this-secret-key-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Database
    DATABASE_URL: str = "sqlite:///./distributed_memory_grid.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Distributed system
    MASTER_HOST: str = "127.0.0.1"
    MASTER_PORT: int = 50051
    WORKER_PORT: int = 50052
    HEARTBEAT_INTERVAL: int = 10
    WORKER_TIMEOUT: int = 30

    # Model configuration
    DEFAULT_MODEL: str = "gpt2"
    MODEL_CACHE_DIR: str = "./models"
    MAX_TOKENS: int = 512
    DEFAULT_TEMPERATURE: float = 0.7

    # Memory configuration
    KV_CACHE_MAX_SIZE: int = 4096
    MEMORY_POOL_SIZE: int = 1024

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()