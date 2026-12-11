"""SQLite persistence service for chat sessions and message history."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.database import get_connection
from app.models import ChatMessageOut, ChatSessionOut, RetrievedFAQ


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ChatService:
    """Handles chat sessions and messages stored in SQLite."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def create_or_get_session(self, session_id: Optional[str], initial_message: str) -> str:
        """Ensure a chat session exists, creating one with a concise title if needed."""
        now = _utc_now_iso()
        target_id = (session_id or "").strip() or str(uuid.uuid4())

        with get_connection(self._db_path) as conn:
            row = conn.execute(
                "SELECT id FROM chat_sessions WHERE id = ?",
                (target_id,),
            ).fetchone()

            if row is None:
                clean_title = " ".join(initial_message.strip().split())
                title = clean_title[:56] + ("..." if len(clean_title) > 56 else "")
                if not title:
                    title = "New Support Conversation"
                conn.execute(
                    """
                    INSERT INTO chat_sessions (id, title, created_at, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (target_id, title, now, now),
                )
            else:
                conn.execute(
                    "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
                    (now, target_id),
                )

        return target_id

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        sources: Optional[List[RetrievedFAQ]] = None,
        top_similarity: Optional[float] = None,
        is_grounded: bool = True,
    ) -> ChatMessageOut:
        """Persist a user or assistant message and update session timestamp."""
        now = _utc_now_iso()
        serialized_sources = json.dumps([s.model_dump() for s in (sources or [])])

        with get_connection(self._db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO chat_messages (
                    session_id, role, content, matched_faqs, top_similarity, is_grounded, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    serialized_sources,
                    top_similarity,
                    1 if is_grounded else 0,
                    now,
                ),
            )
            message_id = int(cursor.lastrowid)
            conn.execute(
                "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
                (now, session_id),
            )

        return ChatMessageOut(
            id=message_id,
            session_id=session_id,
            role=role,
            content=content,
            sources=sources or [],
            top_similarity=top_similarity,
            is_grounded=is_grounded,
            created_at=now,
        )

    def get_sessions(self) -> List[ChatSessionOut]:
        """List all chat sessions ordered by most recently updated."""
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    s.id,
                    s.title,
                    s.created_at,
                    s.updated_at,
                    COUNT(m.id) AS message_count
                FROM chat_sessions s
                LEFT JOIN chat_messages m ON m.session_id = s.id
                GROUP BY s.id
                ORDER BY s.updated_at DESC
                """
            ).fetchall()

        return [
            ChatSessionOut(
                id=row["id"],
                title=row["title"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                message_count=int(row["message_count"]),
            )
            for row in rows
        ]

    def get_session_messages(self, session_id: str) -> List[ChatMessageOut]:
        """Return all messages in a session in chronological order."""
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, session_id, role, content, matched_faqs, top_similarity, is_grounded, created_at
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()

        messages: List[ChatMessageOut] = []
        for row in rows:
            raw_sources = json.loads(row["matched_faqs"] or "[]")
            sources = [RetrievedFAQ(**item) for item in raw_sources]
            messages.append(
                ChatMessageOut(
                    id=int(row["id"]),
                    session_id=row["session_id"],
                    role=row["role"],
                    content=row["content"],
                    sources=sources,
                    top_similarity=row["top_similarity"],
                    is_grounded=bool(row["is_grounded"]),
                    created_at=row["created_at"],
                )
            )
        return messages

    def get_recent_turns(self, session_id: str, limit: int = 4) -> List[Dict[str, str]]:
        """Return recent role/content pairs for conversational context."""
        messages = self.get_session_messages(session_id)
        return [{"role": m.role, "content": m.content} for m in messages[-limit:]]

    def delete_session(self, session_id: str) -> bool:
        """Delete a single chat session and its messages."""
        with get_connection(self._db_path) as conn:
            cursor = conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
            return cursor.rowcount > 0

    def clear_all_history(self) -> int:
        """Delete all chat sessions and messages; return number of sessions removed."""
        with get_connection(self._db_path) as conn:
            cursor = conn.execute("DELETE FROM chat_sessions")
            return int(cursor.rowcount)
