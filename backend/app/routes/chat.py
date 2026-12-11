"""Chat and conversation history API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_chat_service, get_rag_service
from app.models import (
    ChatMessageOut,
    ChatRequest,
    ChatResponse,
    ChatSessionOut,
    DeleteResponse,
)
from app.services.chat_service import ChatService
from app.services.gemini_service import GeminiAPIError, GeminiConfigurationError
from app.services.rag_service import RAGService

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
def send_chat_message(
    payload: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
    rag_service: RAGService = Depends(get_rag_service),
) -> ChatResponse:
    """Process a student question through the Gemini RAG pipeline and persist chat history."""
    question = payload.message.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty or whitespace.",
        )

    session_id = chat_service.create_or_get_session(payload.session_id, question)
    recent_turns = chat_service.get_recent_turns(session_id, limit=4)

    try:
        answer, sources, top_similarity, is_grounded = rag_service.answer_question(
            question=question,
            chat_history=recent_turns,
        )
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except GeminiAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    user_msg = chat_service.add_message(
        session_id=session_id,
        role="user",
        content=question,
        sources=[],
        top_similarity=None,
        is_grounded=True,
    )
    assistant_msg = chat_service.add_message(
        session_id=session_id,
        role="assistant",
        content=answer,
        sources=sources,
        top_similarity=top_similarity,
        is_grounded=is_grounded,
    )

    return ChatResponse(
        session_id=session_id,
        user_message_id=user_msg.id,
        assistant_message_id=assistant_msg.id,
        answer=answer,
        is_grounded=is_grounded,
        top_similarity=top_similarity,
        sources=sources,
        created_at=assistant_msg.created_at,
    )


@router.get("/sessions", response_model=List[ChatSessionOut])
def list_chat_sessions(
    chat_service: ChatService = Depends(get_chat_service),
) -> List[ChatSessionOut]:
    """List all saved student support chat sessions."""
    return chat_service.get_sessions()


@router.get("/history/{session_id}", response_model=List[ChatMessageOut])
def get_chat_history(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service),
) -> List[ChatMessageOut]:
    """Retrieve full message history for a given session ID."""
    return chat_service.get_session_messages(session_id)


@router.delete("/history/{session_id}", response_model=DeleteResponse)
def delete_chat_session(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service),
) -> DeleteResponse:
    """Delete a specific chat session and all of its messages."""
    deleted = chat_service.delete_session(session_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found.",
        )
    return DeleteResponse(deleted=True, detail="Chat session deleted.")


@router.delete("/history", response_model=DeleteResponse)
def clear_all_chat_history(
    chat_service: ChatService = Depends(get_chat_service),
) -> DeleteResponse:
    """Clear all saved chat sessions and messages."""
    count = chat_service.clear_all_history()
    return DeleteResponse(deleted=True, detail=f"Cleared {count} chat session(s).")
