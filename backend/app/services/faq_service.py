"""FAQ knowledge base loading, filtering, and search service."""

import json
from collections import Counter
from pathlib import Path
from typing import List, Optional

from app.config import get_settings
from app.models import FAQCategorySummary, FAQItem


class FAQService:
    """Manages structured college FAQ records loaded from JSON."""

    def __init__(self, faq_path: Optional[Path] = None) -> None:
        self._faq_path = faq_path or get_settings().faq_file_path
        self._faqs: List[FAQItem] = []
        self.reload()

    def reload(self) -> List[FAQItem]:
        """Load FAQs from the JSON knowledge base file."""
        if not self._faq_path.exists():
            raise FileNotFoundError(f"FAQ knowledge base not found at {self._faq_path}")

        with self._faq_path.open("r", encoding="utf-8") as f:
            raw_items = json.load(f)

        self._faqs = [FAQItem(**item) for item in raw_items]
        return self._faqs

    def get_all(
        self,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[FAQItem]:
        """Return FAQs optionally filtered by category and keyword search."""
        results = self._faqs

        if category and category.lower() != "all":
            cat_lower = category.strip().lower()
            results = [faq for faq in results if faq.category.lower() == cat_lower]

        if search and search.strip():
            query = search.strip().lower()
            results = [
                faq
                for faq in results
                if query in faq.question.lower()
                or query in faq.answer.lower()
                or query in faq.category.lower()
                or any(query in kw.lower() for kw in faq.keywords)
            ]

        return results

    def get_categories(self) -> List[FAQCategorySummary]:
        """Return distinct FAQ categories with entry counts."""
        counts = Counter(faq.category for faq in self._faqs)
        return [FAQCategorySummary(name=name, count=count) for name, count in counts.items()]

    def get_suggested_questions(self, limit: int = 6) -> List[FAQItem]:
        """Return a diverse sample of starter questions across categories."""
        seen_categories: set[str] = set()
        suggested: List[FAQItem] = []

        for faq in self._faqs:
            if faq.category not in seen_categories:
                suggested.append(faq)
                seen_categories.add(faq.category)
            if len(suggested) >= limit:
                break

        return suggested
