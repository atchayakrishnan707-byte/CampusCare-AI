"""FAQ knowledge base API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_faq_service
from app.models import FAQCategorySummary, FAQItem
from app.services.faq_service import FAQService

router = APIRouter(prefix="/api/faqs", tags=["FAQs"])


@router.get("", response_model=List[FAQItem])
def list_faqs(
    category: Optional[str] = Query(default=None, description="Filter by FAQ category"),
    search: Optional[str] = Query(default=None, description="Search keyword across question, answer, and tags"),
    faq_service: FAQService = Depends(get_faq_service),
) -> List[FAQItem]:
    """Return structured college FAQs with optional category and search filtering."""
    return faq_service.get_all(category=category, search=search)


@router.get("/categories", response_model=List[FAQCategorySummary])
def list_faq_categories(
    faq_service: FAQService = Depends(get_faq_service),
) -> List[FAQCategorySummary]:
    """Return all FAQ categories along with the number of entries in each."""
    return faq_service.get_categories()


@router.get("/suggested", response_model=List[FAQItem])
def list_suggested_questions(
    limit: int = Query(default=6, ge=1, le=12),
    faq_service: FAQService = Depends(get_faq_service),
) -> List[FAQItem]:
    """Return a curated set of suggested starter questions across categories."""
    return faq_service.get_suggested_questions(limit=limit)
