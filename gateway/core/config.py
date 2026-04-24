from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GATEWAY_PORT: int = 8000
    WORKER_URL: str = "http://127.0.0.1:8001"
    CORS_ORIGINS: str = "*"
    WORKER_TIMEOUT: float = 120.0
    WORKER_HEALTH_INTERVAL: float = 10.0


settings = Settings()
