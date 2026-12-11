"""Retrieval-Augmented Generation (RAG) pipeline using Gemini embeddings and cosine similarity."""

import hashlib
import json
import logging
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.config import Settings, get_settings
from app.models import FAQItem, RetrievedFAQ
from app.services.faq_service import FAQService
from app.services.gemini_service import GeminiConfigurationError, GeminiService

logger = logging.getLogger(__name__)


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return dot_product / (norm_a * norm_b)


class RAGService:
    """End-to-end RAG service: prepare docs -> embed -> cosine similarity -> grounded generation."""

    def __init__(
        self,
        faq_service: FAQService,
        gemini_service: GeminiService,
        settings: Optional[Settings] = None,
        cache_path: Optional[Path] = None,
    ) -> None:
        self._faq_service = faq_service
        self._gemini_service = gemini_service
        self._settings = settings or get_settings()
        self._cache_path = cache_path or self._settings.embeddings_cache_path

        self._faqs: List[FAQItem] = []
        self._embeddings: List[List[float]] = []
        self._index_hash: Optional[str] = None

    @property
    def is_index_ready(self) -> bool:
        return bool(self._faqs) and len(self._faqs) == len(self._embeddings)

    @staticmethod
    def prepare_faq_document(faq: FAQItem) -> str:
        """Format a structured FAQ item into a focused embedding-ready document string."""
        keywords = ", ".join(faq.keywords) if faq.keywords else ""
        parts = [
            f"Category: {faq.category}",
            f"Question: {faq.question}",
            f"Answer: {faq.answer}",
        ]
        if keywords:
            parts.append(f"Keywords: {keywords}")
        return "\n".join(parts)

    def _compute_corpus_hash(self, documents: List[str]) -> str:
        hasher = hashlib.sha256()
        hasher.update(self._settings.gemini_embedding_model.encode("utf-8"))
        for doc in documents:
            hasher.update(doc.encode("utf-8"))
        return hasher.hexdigest()

    def _load_cached_embeddings(self, expected_hash: str) -> Optional[List[List[float]]]:
        if not self._cache_path.exists():
            return None
        try:
            with self._cache_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
            if payload.get("hash") == expected_hash and isinstance(payload.get("embeddings"), list):
                return payload["embeddings"]
        except Exception as exc:
            logger.warning("Failed to read embedding cache: %s", exc)
        return None

    def _save_cached_embeddings(self, corpus_hash: str, embeddings: List[List[float]]) -> None:
        try:
            self._cache_path.parent.mkdir(parents=True, exist_ok=True)
            with self._cache_path.open("w", encoding="utf-8") as f:
                json.dump({"hash": corpus_hash, "embeddings": embeddings}, f)
        except Exception as exc:
            logger.warning("Failed to write embedding cache: %s", exc)

    def ensure_index_ready(self, force_rebuild: bool = False) -> bool:
        """Load cached FAQ embeddings or generate them via Gemini Embeddings API."""
        faqs = self._faq_service.get_all()
        documents = [self.prepare_faq_document(faq) for faq in faqs]
        corpus_hash = self._compute_corpus_hash(documents)

        if not force_rebuild and self.is_index_ready and self._index_hash == corpus_hash:
            return True

        if not force_rebuild:
            cached = self._load_cached_embeddings(corpus_hash)
            if cached is not None and len(cached) == len(faqs):
                self._faqs = faqs
                self._embeddings = cached
                self._index_hash = corpus_hash
                logger.info("Loaded %d FAQ embeddings from cache.", len(faqs))
                return True

        embeddings = self._gemini_service.embed_documents(documents)
        self._faqs = faqs
        self._embeddings = embeddings
        self._index_hash = corpus_hash
        self._save_cached_embeddings(corpus_hash, embeddings)
        logger.info("Generated and cached %d FAQ embeddings via Gemini.", len(faqs))
        return True

    def warm_start(self) -> None:
        """Attempt to initialize embeddings on server startup without crashing if key is missing."""
        try:
            self.ensure_index_ready()
        except GeminiConfigurationError as exc:
            logger.warning("RAG warm-start skipped: %s", exc)
        except Exception as exc:
            logger.warning("RAG warm-start encountered an error: %s", exc)

    def retrieve_relevant_faqs(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> Tuple[List[RetrievedFAQ], Optional[float]]:
        """Embed query, compute cosine similarity against all FAQs, and return top matches."""
        self.ensure_index_ready()

        k = top_k if top_k is not None else self._settings.top_k_results
        min_sim = threshold if threshold is not None else self._settings.similarity_threshold

        query_embedding = self._gemini_service.embed_text(query, task_type="RETRIEVAL_QUERY")

        scored: List[Tuple[float, FAQItem]] = []
        for faq, faq_embedding in zip(self._faqs, self._embeddings):
            sim = cosine_similarity(query_embedding, faq_embedding)
            scored.append((sim, faq))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_similarity = round(scored[0][0], 4) if scored else None

        relevant: List[RetrievedFAQ] = []
        for sim, faq in scored[:k]:
            if sim >= min_sim:
                relevant.append(
                    RetrievedFAQ(
                        id=faq.id,
                        category=faq.category,
                        question=faq.question,
                        answer=faq.answer,
                        office=faq.office,
                        contact_email=faq.contact_email,
                        similarity=round(sim, 4),
                    )
                )

        return relevant, top_similarity

    def _build_unavailable_fallback(self) -> str:
        return (
            "I could not find official information in the CampusCare knowledge base that "
            "sufficiently answers your question. To ensure you receive accurate policy details, "
            "please contact College Student Support directly:\n\n"
            f"- **Email:** {self._settings.support_email}\n"
            f"- **Phone:** {self._settings.support_phone}\n"
            f"- **Office:** {self._settings.support_office}"
        )

    def answer_question(
        self,
        question: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
    ) -> Tuple[str, List[RetrievedFAQ], Optional[float], bool]:
        """Run the complete RAG workflow and return (answer, sources, top_similarity, is_grounded)."""
        relevant_faqs, top_similarity = self.retrieve_relevant_faqs(question)

        if not relevant_faqs:
            return self._build_unavailable_fallback(), [], top_similarity, False

        context_blocks: List[str] = []
        for idx, item in enumerate(relevant_faqs, start=1):
            context_blocks.append(
                f"[Source {idx} | ID: {item.id} | Category: {item.category} | Similarity: {item.similarity}]\n"
                f"Question: {item.question}\n"
                f"Official Answer: {item.answer}\n"
                f"Responsible Office: {item.office or 'Student Services Center'}\n"
                f"Contact Email: {item.contact_email or self._settings.support_email}"
            )

        answer = self._gemini_service.generate_grounded_answer(
            question=question,
            context_blocks=context_blocks,
            chat_history=chat_history,
        )
        return answer, relevant_faqs, top_similarity, True
