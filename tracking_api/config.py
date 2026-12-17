
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    API_KEYS: str = "key-123"
    COURIER_TIMEOUT_SECONDS: float = 2.0
    WEBHOOK_SECRET: str = "development-secret"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
