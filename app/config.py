from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RAG Contracts API"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/rag_contracts"
    embedding_dimensions: int = 128

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
