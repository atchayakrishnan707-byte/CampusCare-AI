"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed application settings for CampusCare AI."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"

    similarity_threshold: float = 0.72
    top_k_results: int = 4

    database_path: str = str(BACKEND_DIR / "campuscare.db")
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "https://campus-care-ai-oyh4-eight.vercel.app"
    )
    cors_origin_regex: str = r"^https://campus-care-ai.*\.vercel\.app$"

    support_email: str = "support@campuscare.edu"
    support_phone: str = "+1 (800) 555-0199"
    support_office: str = "Student Services Center, Room 101 (Mon-Fri, 9:00 AM - 5:00 PM)"

    @property
    def cors_origin_list(self) -> List[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def resolved_database_path(self) -> Path:
        db_path = Path(self.database_path)
        if not db_path.is_absolute():
            return (BACKEND_DIR / db_path).resolve()
        return db_path

    @property
    def faq_file_path(self) -> Path:
        return Path(__file__).resolve().parent / "data" / "faqs.json"

    @property
    def embeddings_cache_path(self) -> Path:
        return Path(__file__).resolve().parent / "data" / "faq_embeddings.json"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
