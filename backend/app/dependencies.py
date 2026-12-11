"""Shared FastAPI dependency container for application services."""

from functools import lru_cache

from app.config import get_settings
from app.services.chat_service import ChatService
from app.services.faq_service import FAQService
from app.services.gemini_service import GeminiService
from app.services.rag_service import RAGService


@lru_cache
def get_faq_service() -> FAQService:
    return FAQService()


@lru_cache
def get_gemini_service() -> GeminiService:
    return GeminiService(settings=get_settings())


@lru_cache
def get_rag_service() -> RAGService:
    return RAGService(
        faq_service=get_faq_service(),
        gemini_service=get_gemini_service(),
        settings=get_settings(),
    )


@lru_cache
def get_chat_service() -> ChatService:
    return ChatService()
