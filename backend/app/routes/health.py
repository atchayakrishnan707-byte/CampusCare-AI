"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.database import get_connection
from app.dependencies import get_faq_service, get_gemini_service, get_rag_service
from app.models import HealthResponse
from app.services.faq_service import FAQService
from app.services.gemini_service import GeminiService
from app.services.rag_service import RAGService

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_settings),
    faq_service: FAQService = Depends(get_faq_service),
    gemini_service: GeminiService = Depends(get_gemini_service),
    rag_service: RAGService = Depends(get_rag_service),
) -> HealthResponse:
    """Report database connectivity, FAQ count, and RAG/Gemini readiness."""
    db_status = "ok"
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        faq_count=len(faq_service.get_all()),
        embeddings_ready=rag_service.is_index_ready,
        gemini_configured=gemini_service.is_configured,
        chat_model=settings.gemini_chat_model,
        embedding_model=settings.gemini_embedding_model,
        similarity_threshold=settings.similarity_threshold,
    )
