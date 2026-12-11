"""Automated tests for RAG pipeline, SQLite chat history, FAQ service, and FastAPI endpoints."""

from pathlib import Path
from typing import Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.database import init_db
from app.dependencies import (
    get_chat_service,
    get_faq_service,
    get_gemini_service,
    get_rag_service,
)
from app.main import create_app
from app.services.chat_service import ChatService
from app.services.faq_service import FAQService
from app.services.rag_service import RAGService, cosine_similarity


class FakeGeminiService:
    """Deterministic fake Gemini client for testing RAG math, retrieval, and fallback."""

    is_configured = True

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        for text in texts:
            lower = text.lower()
            if "attendance" in lower:
                vectors.append([1.0, 0.0, 0.0])
            elif "hostel" in lower:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors

    def embed_text(self, text: str, task_type: str = "RETRIEVAL_QUERY") -> List[float]:
        lower = text.lower()
        if "attendance" in lower:
            return [0.99, 0.05, 0.0]
        if "hostel" in lower:
            return [0.05, 0.99, 0.0]
        # Unrelated query orthogonal to thresholded matches when threshold is high,
        # or test explicit low-similarity vector:
        if "astronaut" in lower or "pizza" in lower:
            return [0.0, 0.0, 0.0]
        return [0.0, 0.0, 1.0]

    def generate_grounded_answer(
        self,
        question: str,
        context_blocks: List[str],
        chat_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        assert context_blocks, "Gemini must receive retrieved FAQ context blocks."
        return f"Grounded answer based on {len(context_blocks)} FAQ source(s) for: {question}"


def test_cosine_similarity_math():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([], []) == 0.0


def test_rag_retrieval_and_fallback(tmp_path: Path):
    settings = Settings(
        gemini_api_key="test-key",
        similarity_threshold=0.75,
        top_k_results=2,
        database_path=str(tmp_path / "test.db"),
    )
    faq_service = FAQService()
    fake_gemini = FakeGeminiService()
    rag = RAGService(
        faq_service=faq_service,
        gemini_service=fake_gemini,  # type: ignore[arg-type]
        settings=settings,
        cache_path=tmp_path / "faq_embeddings.json",
    )

    # Relevant query -> grounded answer with sources
    answer, sources, top_sim, is_grounded = rag.answer_question("What is the minimum attendance?")
    assert is_grounded is True
    assert len(sources) >= 1
    assert top_sim is not None and top_sim >= 0.75
    assert "Grounded answer" in answer

    # Irrelevant query -> safe fallback directing to college support
    fallback_answer, fallback_sources, _, fallback_grounded = rag.answer_question(
        "Do you deliver pepperoni pizza to astronauts?"
    )
    assert fallback_grounded is False
    assert fallback_sources == []
    assert "support@campuscare.edu" in fallback_answer


def test_fastapi_endpoints_end_to_end(tmp_path: Path):
    db_path = tmp_path / "api_test.db"
    init_db(db_path)

    settings = Settings(
        gemini_api_key="test-key",
        similarity_threshold=0.75,
        top_k_results=3,
        database_path=str(db_path),
    )
    faq_service = FAQService()
    fake_gemini = FakeGeminiService()
    rag_service = RAGService(
        faq_service=faq_service,
        gemini_service=fake_gemini,  # type: ignore[arg-type]
        settings=settings,
        cache_path=tmp_path / "embeddings.json",
    )
    chat_service = ChatService(db_path=db_path)

    app = create_app()
    app.dependency_overrides[get_faq_service] = lambda: faq_service
    app.dependency_overrides[get_gemini_service] = lambda: fake_gemini
    app.dependency_overrides[get_rag_service] = lambda: rag_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service

    client = TestClient(app)

    # Health check
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["faq_count"] == 37

    # FAQ categories & search
    cat_res = client.get("/api/faqs/categories")
    assert cat_res.status_code == 200
    assert len(cat_res.json()) == 9

    search_res = client.get("/api/faqs", params={"search": "hostel"})
    assert search_res.status_code == 200
    assert len(search_res.json()) >= 1

    # Chat endpoint + SQLite persistence
    chat_res = client.post("/api/chat", json={"message": "What are the hostel curfew rules?"})
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["is_grounded"] is True
    assert len(chat_data["sources"]) >= 1
    session_id = chat_data["session_id"]

    # Sessions & history
    sessions_res = client.get("/api/chat/sessions")
    assert sessions_res.status_code == 200
    assert len(sessions_res.json()) == 1

    history_res = client.get(f"/api/chat/history/{session_id}")
    assert history_res.status_code == 200
    assert len(history_res.json()) == 2

    # Delete session
    del_res = client.delete(f"/api/chat/history/{session_id}")
    assert del_res.status_code == 200
    assert client.get("/api/chat/sessions").json() == []

    # CORS preflight for Vercel production & preview origins
    for origin in (
        "https://campus-care-ai-oyh4-eight.vercel.app",
        "https://campus-care-ai-git-main-demo.vercel.app",
    ):
        preflight = client.options(
            "/api/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == origin
