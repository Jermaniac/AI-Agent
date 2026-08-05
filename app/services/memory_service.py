from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from app.db.database import Database

INCOMING = "incoming"
OUTGOING = "outgoing"


class MemoryService:
    def __init__(
        self,
        database: Database | None = None,
    ):
        self.db = database or Database()
    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _participants(direction: str) -> tuple[str, str]:
        if direction == OUTGOING:
            return "assistant", "user"

        return "user", "assistant"

    # --------------------------------------------------
    # Conversations
    # --------------------------------------------------

    def get_or_create_conversation(self, phone_number_id: str) -> int:

        now = self._now()

        with self.db.get_connection() as conn:

            row = conn.execute(
                """
                SELECT id
                FROM conversations
                WHERE phone_number_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (phone_number_id,),
            ).fetchone()

            if row:
                return row["id"]

            cursor = conn.execute(
                """
                INSERT INTO conversations (
                    phone_number_id,
                    status,
                    opened_at,
                    last_activity_at,
                    created_at
                )
                VALUES (?, 'open', ?, ?, ?)
                """,
                (
                    phone_number_id,
                    now,
                    now,
                    now,
                ),
            )

            conn.commit()

            return cursor.lastrowid

    # --------------------------------------------------
    # Messages
    # --------------------------------------------------

    def add_message(
        self,
        conversation_id: int,
        direction: str,
        content: str,
    ) -> None:

        now = self._now()

        sender, recipient = self._participants(direction)

        with self.db.get_connection() as conn:

            conn.execute(
                """
                INSERT INTO messages (
                    conversation_id,
                    direction,
                    sender,
                    recipient,
                    content,
                    created_at,
                    message_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    direction,
                    sender,
                    recipient,
                    content,
                    now,
                    "text",
                ),
            )

            conn.execute(
                """
                UPDATE conversations
                SET
                    last_activity_at = ?,
                    total_messages = total_messages + 1
                WHERE id = ?
                """,
                (
                    now,
                    conversation_id,
                ),
            )

            conn.commit()

    def get_memory(
        self,
        conversation_id: int,
        limit: int = 8,
    ) -> list[dict[str, Any]]:

        with self.db.get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    direction,
                    content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (
                    conversation_id,
                    limit,
                ),
            ).fetchall()

        rows.reverse()

        return [
            {
                "role": (
                    "assistant"
                    if row["direction"] == OUTGOING
                    else "user"
                ),
                "content": row["content"],
            }
            for row in rows
        ]

    def get_last_messages(
        self,
        conversation_id: int,
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        return self.get_memory(conversation_id, limit)

    def get_message_count(
        self,
        conversation_id: int,
    ) -> int:

        with self.db.get_connection() as conn:

            row = conn.execute(
                """
                SELECT total_messages
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        return row["total_messages"] if row else 0

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    def get_summary(
        self,
        conversation_id: int,
    ) -> str | None:

        with self.db.get_connection() as conn:

            row = conn.execute(
                """
                SELECT summary
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        return row["summary"] if row else None

    def set_summary(
        self,
        conversation_id: int,
        summary: str,
    ) -> None:

        with self.db.get_connection() as conn:

            conn.execute(
                """
                UPDATE conversations
                SET
                    summary = ?,
                    summary_updated_at = ?,
                    summary_message_count = total_messages
                WHERE id = ?
                """,
                (
                    summary,
                    self._now(),
                    conversation_id,
                ),
            )

            conn.commit()

    def should_summarize(
        self,
        conversation_id: int,
        threshold: int = 20,
    ) -> bool:

        with self.db.get_connection() as conn:

            row = conn.execute(
                """
                SELECT
                    total_messages,
                    summary_message_count
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        if row is None:
            return False

        return (
            row["total_messages"] - row["summary_message_count"]
        ) >= threshold

    # --------------------------------------------------
    # User Facts
    # --------------------------------------------------

    def get_user_facts(
        self,
        conversation_id: int,
    ) -> dict[str, str]:

        with self.db.get_connection() as conn:

            row = conn.execute(
                """
                SELECT user_facts
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        if row is None or not row["user_facts"]:
            return {}

        try:
            return json.loads(row["user_facts"])

        except json.JSONDecodeError:
            return {}

    def upsert_user_fact(
        self,
        conversation_id: int,
        key: str,
        value: str,
    ) -> None:

        facts = self.get_user_facts(conversation_id)
        facts[key] = value

        with self.db.get_connection() as conn:

            conn.execute(
                """
                UPDATE conversations
                SET user_facts = ?
                WHERE id = ?
                """,
                (
                    json.dumps(
                        facts,
                        ensure_ascii=False,
                    ),
                    conversation_id,
                ),
            )

            conn.commit()
