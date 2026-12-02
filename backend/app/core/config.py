from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    QDRANT_URL: str = "http://qdrant:6333"

    ENCRYPTION_KEY: str | None = None

    model_config = SettingsConfigDict(
        case_sensitive=False
    )


settings = Settings()