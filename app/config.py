from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"

    # Anthropic
    anthropic_api_key: str
    anthropic_model: str = "claude-3-5-haiku-20241022"

    # OpenRouter
    openrouter_api_key: str
    openrouter_model: str = "anthropic/claude-3-5-haiku-20241022"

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
