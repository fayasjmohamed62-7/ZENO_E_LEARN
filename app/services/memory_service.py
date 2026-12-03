import uuid
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from app.db import get_connection
from app.config import settings

class MemoryService:
    @classmethod
    def create_conversation(cls, title: Optional[str] = None) -> Dict[str, Any]:
        cid = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        conv_title = title.strip() if title and title.strip() else "New Conversation"
        conn = get_connection()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (cid, conv_title, now, now)
                )
            return {"id": cid, "title": conv_title, "created_at": now, "updated_at": now, "message_count": 0}
        finally:
            conn.close()

    @classmethod
    def list_conversations(cls) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            cursor = conn.execute(
                """
                SELECT c.id, c.title, c.created_at, c.updated_at,
                       COUNT(m.id) as message_count
                FROM conversations c
                LEFT JOIN messages m ON c.id = m.conversation_id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def get_conversation(cls, conversation_id: str) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cursor = conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            conv = dict(row)
            msg_cursor = conn.execute(
                """
                SELECT id, conversation_id, role, content, selected_role, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC
                """,
                (conversation_id,)
            )
            conv["messages"] = [dict(m) for m in msg_cursor.fetchall()]
            return conv
        finally:
            conn.close()

    @classmethod
    def delete_conversation(cls, conversation_id: str) -> bool:
        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
                return cursor.rowcount > 0
        finally:
            conn.close()

    @classmethod
    def save_message(
        cls,
        conversation_id: str,
        role: str,
        content: str,
        selected_role: Optional[str] = None
    ) -> str:
        msg_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute("SELECT id, title FROM conversations WHERE id = ?", (conversation_id,))
                conv = cursor.fetchone()
                if not conv:
                    auto_title = content[:30].strip() or "New Conversation"
                    conn.execute(
                        "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                        (conversation_id, auto_title, now, now)
                    )
                else:
                    if conv["title"] == "New Conversation" and role == "user":
                        auto_title = content[:35].strip()
                        conn.execute(
                            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                            (auto_title, now, conversation_id)
                        )
                    else:
                        conn.execute(
                            "UPDATE conversations SET updated_at = ? WHERE id = ?",
                            (now, conversation_id)
                        )

                conn.execute(
                    """
                    INSERT INTO messages (id, conversation_id, role, content, selected_role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (msg_id, conversation_id, role, content, selected_role, now)
                )
            return msg_id
        finally:
            conn.close()

    @classmethod
    def record_tool_event(
        cls,
        conversation_id: str,
        message_id: str,
        stage: str,
        tool_name: Optional[str],
        input_payload: Any,
        output_payload: Any,
        elapsed_ms: float,
        status: str = "ok"
    ) -> None:
        event_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        conn = get_connection()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO tool_events (id, conversation_id, message_id, stage, tool_name, input_payload, output_payload, elapsed_ms, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        conversation_id,
                        message_id,
                        stage,
                        tool_name,
                        json.dumps(input_payload) if input_payload is not None else None,
                        json.dumps(output_payload) if output_payload is not None else None,
                        elapsed_ms,
                        status,
                        now
                    )
                )
        finally:
            conn.close()

    @classmethod
    def get_recent_history(cls, conversation_id: str, max_messages: Optional[int] = None) -> List[Dict[str, str]]:
        limit = max_messages or settings.max_history_messages
        conn = get_connection()
        try:
            cursor = conn.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (conversation_id, limit)
            )
            rows = cursor.fetchall()
            history = [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
            return history
        finally:
            conn.close()
