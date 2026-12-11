"""Pydantic schemas for requests, responses, and domain entities."""

from typing import List, Optional
from pydantic import BaseModel, Field


class FAQItem(BaseModel):
    """Single structured FAQ entry from the college knowledge base."""

    id: str
    category: str
    question: str
    answer: str
    keywords: List[str] = Field(default_factory=list)
    office: str = ""
    contact_email: str = ""


class FAQCategorySummary(BaseModel):
    """Summary of an FAQ category and its entry count."""

    name: str
    count: int


class RetrievedFAQ(BaseModel):
    """FAQ entry returned by cosine-similarity retrieval."""

    id: str
    category: str
    question: str
    answer: str
    office: str = ""
    contact_email: str = ""
    similarity: float = Field(..., ge=-1.0, le=1.0)


class ChatRequest(BaseModel):
    """Incoming student question payload."""

    message: str = Field(..., min_length=1, max_length=2000, description="Student question text")
    session_id: Optional[str] = Field(default=None, max_length=100, description="Optional chat session ID")


class ChatResponse(BaseModel):
    """RAG-grounded assistant response returned to the frontend."""

    session_id: str
    user_message_id: int
    assistant_message_id: int
    answer: str
    is_grounded: bool
    top_similarity: Optional[float] = None
    sources: List[RetrievedFAQ] = Field(default_factory=list)
    created_at: str


class ChatMessageOut(BaseModel):
    """Persisted chat message record."""

    id: int
    session_id: str
    role: str
    content: str
    sources: List[RetrievedFAQ] = Field(default_factory=list)
    top_similarity: Optional[float] = None
    is_grounded: bool = True
    created_at: str


class ChatSessionOut(BaseModel):
    """Summary of a persisted chat session."""

    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class DeleteResponse(BaseModel):
    """Standard deletion acknowledgement."""

    deleted: bool
    detail: str


class HealthResponse(BaseModel):
    """System health and RAG readiness status."""

    status: str
    database: str
    faq_count: int
    embeddings_ready: bool
    gemini_configured: bool
    chat_model: str
    embedding_model: str
    similarity_threshold: float
