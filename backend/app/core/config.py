from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    All app settings loaded from .env file.
    Pydantic automatically reads .env and validates every variable.
    If a required variable is missing — it crashes immediately with a clear error.
    """

    # ── App ────────────────────────────────────────────────────
    APP_NAME: str = "Enterprise AI Knowledge Platform"
    ENV: str = "development"
    DEBUG: bool = True

    # ── Auth ───────────────────────────────────────────────────
    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # ── PostgreSQL ─────────────────────────────────────────────
    POSTGRES_USER: str = "ai_platform"
    POSTGRES_PASSWORD: str = "ai_platform"
    POSTGRES_DB: str = "ai_platform"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    # ── Redis ──────────────────────────────────────────────────
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    # ── Storage ────────────────────────────────────────────────
    UPLOAD_DIR: str = "/app/storage/uploads"
    FAISS_INDEX_PATH: str = "/app/storage/vector_index/index.faiss"
    LLM_MODEL_PATH: str = "/app/storage/models/model.gguf"

    @property
    def DATABASE_URL(self) -> str:
        """
        Builds the full PostgreSQL connection string automatically.
        Example output:
        postgresql://ai_platform:ai_platform@postgres:5432/ai_platform
        """
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# Single instance used everywhere in the app
# Any file just does: from app.core.config import settings
settings = Settings()