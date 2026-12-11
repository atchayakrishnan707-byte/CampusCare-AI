"""Google Gemini API integration for embeddings and grounded answer generation."""

from typing import Dict, List, Optional

from google import genai
from google.genai import types

from app.config import Settings, get_settings


class GeminiConfigurationError(RuntimeError):
    """Raised when the Gemini API key is missing or invalid."""


class GeminiAPIError(RuntimeError):
    """Raised when a Gemini API request fails."""


class GeminiService:
    """Wrapper around the official google-genai SDK."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._client: Optional[genai.Client] = None

    @property
    def is_configured(self) -> bool:
        key = (self._settings.gemini_api_key or "").strip()
        return bool(key) and key != "your_google_gemini_api_key_here"

    def _get_client(self) -> genai.Client:
        if not self.is_configured:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured. Add a valid key to backend/.env and restart the server."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self._settings.gemini_api_key.strip())
        return self._client

    def embed_text(self, text: str, task_type: str = "RETRIEVAL_QUERY") -> List[float]:
        """Generate a vector embedding for a single text string."""
        client = self._get_client()
        try:
            response = client.models.embed_content(
                model=self._settings.gemini_embedding_model,
                contents=text,
                config=types.EmbedContentConfig(task_type=task_type),
            )
            if not response.embeddings or not response.embeddings[0].values:
                raise GeminiAPIError("Gemini returned an empty embedding vector.")
            return list(response.embeddings[0].values)
        except GeminiConfigurationError:
            raise
        except Exception as exc:
            raise GeminiAPIError(f"Failed to generate embedding: {exc}") from exc

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Generate vector embeddings for a batch of FAQ documents."""
        if not texts:
            return []

        client = self._get_client()
        embeddings: List[List[float]] = []
        batch_size = 20

        try:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                response = client.models.embed_content(
                    model=self._settings.gemini_embedding_model,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
                )
                if not response.embeddings or len(response.embeddings) != len(batch):
                    raise GeminiAPIError("Gemini returned an unexpected number of document embeddings.")
                for item in response.embeddings:
                    embeddings.append(list(item.values))
            return embeddings
        except GeminiConfigurationError:
            raise
        except Exception as exc:
            raise GeminiAPIError(f"Failed to generate FAQ document embeddings: {exc}") from exc

    def generate_grounded_answer(
        self,
        question: str,
        context_blocks: List[str],
        chat_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate a student support answer strictly grounded in retrieved FAQ context."""
        client = self._get_client()

        system_instruction = (
            "You are CampusCare AI, the official college student customer-support assistant. "
            "Your job is to answer student questions accurately using ONLY the retrieved college FAQ "
            "context provided below.\n\n"
            "Strict Rules:\n"
            "1. Rely exclusively on the provided FAQ context. Do NOT invent, assume, or fabricate "
            "college policies, dates, fees, or contact details.\n"
            "2. If the provided context only partially answers the question, state clearly what is "
            "covered in the official policy and direct the student to the relevant campus office "
            "from the context (or support@campuscare.edu) for the remaining details.\n"
            "3. Keep your tone professional, clear, empathetic, and concise. Use bullet points when "
            "listing steps, documents, or requirements.\n"
            "4. Mention the relevant campus office or email when helpful."
        )

        history_section = ""
        if chat_history:
            recent = chat_history[-4:]
            formatted_turns = [
                f"{turn['role'].capitalize()}: {turn['content']}" for turn in recent
            ]
            history_section = "Recent Conversation Context:\n" + "\n".join(formatted_turns) + "\n\n"

        context_section = "\n\n---\n\n".join(context_blocks)
        prompt = (
            f"{history_section}"
            f"Retrieved Official College FAQ Context:\n{context_section}\n\n"
            f"Student Question: {question}\n\n"
            "Provide a clear, helpful answer grounded strictly in the retrieved context above."
        )

        try:
            response = client.models.generate_content(
                model=self._settings.gemini_chat_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                ),
            )
            text = (response.text or "").strip()
            if not text:
                raise GeminiAPIError("Gemini returned an empty response.")
            return text
        except GeminiConfigurationError:
            raise
        except Exception as exc:
            raise GeminiAPIError(f"Failed to generate grounded answer: {exc}") from exc
