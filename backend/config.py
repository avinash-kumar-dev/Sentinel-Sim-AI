"""FastAPI application configuration."""
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    gemini_api_key: Optional[str] = Field(default="", alias="GEMINI_API_KEY")
    openrouter_api_key: Optional[str] = Field(default=None, alias="OPENROUTER_API_KEY")
    firecrawl_api_key: Optional[str] = Field(default=None, alias="FIRECRAWL_API_KEY")
    
    # LLM Configuration
    primary_model: str = Field(default="gemini-3-flash", alias="PRIMARY_MODEL")
    primary_base_url: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta/openai/",
        alias="PRIMARY_BASE_URL"
    )
    fallback_model: str = Field(
        default="mistralai/mistral-7b-instruct:free",
        alias="FALLBACK_MODEL"
    )
    fallback_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        alias="FALLBACK_BASE_URL"
    )
    
    # Paths
    data_dir: Path = Field(default=Path("backend/data"), alias="DATA_DIR")
    kuzu_db_path: Path = Field(default=Path("backend/data/db/kuzu"), alias="KUZU_DB_PATH")
    chroma_persist_dir: Path = Field(
        default=Path("backend/data/db/chroma"),
        alias="CHROMA_PERSIST_DIR"
    )
    sqlite_db_path: Path = Field(
        default=Path("backend/data/db/app.db"),
        alias="SQLITE_DB_PATH"
    )
    
    # Simulation defaults (user overrideable, backend enforces max)
    default_max_rounds: int = Field(default=36, alias="DEFAULT_MAX_ROUNDS")
    default_agent_count: int = Field(default=12, alias="DEFAULT_AGENT_COUNT")
    max_rounds: int = Field(default=72, alias="MAX_ROUNDS")
    max_agents: int = Field(default=20, alias="MAX_AGENTS")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()
