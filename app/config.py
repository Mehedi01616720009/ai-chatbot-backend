from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"

    # Anthropic
    anthropic_api_key: str

    # Database
    database_url: str

    # Redis
    redis_url: str

    # Semantic Cache
    similarity_threshold: float = 0.90
    embedding_model: str = "all-MiniLM-L6-v2"

    # RAG
    top_k_rag: int = 3


settings = Settings()
