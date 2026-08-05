from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from app.db.database import database


class DashboardService:
    def __init__(self, db_path: Optional[str] = None):
        self.db = database if db_path is None else __import__("app.db.database", fromlist=["Database"]).Database(db_path)

    def record_message(
        self,
        conversation_id: str,
        direction: str,
        content: str,
        sender: str,
        recipient: str,
        timestamp: Optional[str] = None,
        message_type: str = "text",
    ) -> None:
        ts = timestamp or datetime.utcnow().isoformat()
        conn = self.db.get_connection()
        try:
            conn.execute(
                """
                INSERT INTO conversations (conversation_id, phone_number_id, opened_at, last_activity_at, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(conversation_id) DO UPDATE SET
                    last_activity_at = excluded.last_activity_at,
                    total_messages = total_messages + 1
                """,
                (conversation_id, sender if direction == "incoming" else recipient, ts, ts, ts),
            )
            conn.execute(
                """
                INSERT INTO messages (
                    conversation_id, direction, sender, recipient, content, created_at, message_type
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (conversation_id, direction, sender, recipient, content, ts, message_type),
            )
            conn.execute(
                """
                UPDATE conversations
                SET total_messages = (
                    SELECT COUNT(*) FROM messages WHERE messages.conversation_id = conversations.conversation_id
                )
                WHERE conversation_id = ?
                """,
                (conversation_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def seed_demo_data(self) -> Dict[str, Any]:
        demo_rows = [
            {
                "conversation_id": "demo-001",
                "direction": "incoming",
                "content": "Hola, ¿tienen disponibilidad para hoy?",
                "sender": "+5491123456789",
                "recipient": "bot",
                "timestamp": "2026-07-16T09:00:00",
            },
            {
                "conversation_id": "demo-001",
                "direction": "outgoing",
                "content": "Sí, tenemos disponibilidad. ¿Qué tipo de habitación necesita?",
                "sender": "bot",
                "recipient": "+5491123456789",
                "timestamp": "2026-07-16T09:01:00",
            },
            {
                "conversation_id": "demo-002",
                "direction": "incoming",
                "content": "¿Tienen parking?",
                "sender": "+5491155554444",
                "recipient": "bot",
                "timestamp": "2026-07-16T10:30:00",
            },
        ]

        for row in demo_rows:
            self.record_message(
                conversation_id=row["conversation_id"],
                direction=row["direction"],
                content=row["content"],
                sender=row["sender"],
                recipient=row["recipient"],
                timestamp=row["timestamp"],
            )

        return {
            "message": "Demo data inserted successfully",
            "inserted_messages": len(demo_rows),
        }

    def list_conversations(self) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            rows = conn.execute(
                """
                SELECT conversation_id, phone_number_id, status, total_messages, opened_at, last_activity_at
                FROM conversations
                ORDER BY last_activity_at DESC
                """
            ).fetchall()
        finally:
            conn.close()

        return [
            {
                "conversation_id": row["conversation_id"],
                "phone_number_id": row["phone_number_id"],
                "status": row["status"],
                "total_messages": row["total_messages"],
                "opened_at": row["opened_at"],
                "last_activity_at": row["last_activity_at"],
            }
            for row in rows
        ]

    def get_dashboard_metrics(self) -> Dict[str, Any]:
        conn = self.db.get_connection()
        try:
            conversations = conn.execute(
                "SELECT conversation_id, phone_number_id, status, total_messages FROM conversations"
            ).fetchall()
            incoming_messages = conn.execute(
                "SELECT COUNT(*) as count FROM messages WHERE direction = 'incoming'"
            ).fetchone()["count"]
            outgoing_messages = conn.execute(
                "SELECT COUNT(*) as count FROM messages WHERE direction = 'outgoing'"
            ).fetchone()["count"]
            messages_by_day = conn.execute(
                """
                SELECT substr(created_at, 1, 10) as day, COUNT(*) as messages
                FROM messages
                GROUP BY substr(created_at, 1, 10)
                ORDER BY day DESC
                LIMIT 7
                """
            ).fetchall()
            messages_by_hour = conn.execute(
                """
                SELECT substr(created_at, 12, 2) as hour, COUNT(*) as messages
                FROM messages
                GROUP BY substr(created_at, 12, 2)
                ORDER BY hour ASC
                """
            ).fetchall()
            top_questions = conn.execute(
                """
                SELECT content as question, COUNT(*) as count, MAX(created_at) as last_seen
                FROM messages
                WHERE direction = 'incoming'
                GROUP BY content
                ORDER BY count DESC, last_seen DESC
                LIMIT 5
                """
            ).fetchall()
            response_pairs = conn.execute(
                """
                SELECT m1.created_at as incoming_time, m2.created_at as outgoing_time
                FROM messages m1
                JOIN messages m2
                  ON m1.conversation_id = m2.conversation_id
                 AND m1.direction = 'incoming'
                 AND m2.direction = 'outgoing'
                 AND m2.created_at >= m1.created_at
                ORDER BY m1.created_at ASC
                LIMIT 50
                """
            ).fetchall()
        finally:
            conn.close()

        active_users = len({row["phone_number_id"] for row in conversations})
        top_clients = []
        client_map: Dict[str, Dict[str, Any]] = {}
        for row in conversations:
            client_name = row["phone_number_id"]
            if client_name not in client_map:
                client_map[client_name] = {"name": client_name, "conversations": 0, "cost": 0.0}
            client_map[client_name]["conversations"] += 1

        for client in client_map.values():
            top_clients.append(client)

        total_response_seconds = 0
        response_count = 0
        for pair in response_pairs:
            try:
                incoming_dt = datetime.fromisoformat(pair["incoming_time"])
                outgoing_dt = datetime.fromisoformat(pair["outgoing_time"])
                delta = (outgoing_dt - incoming_dt).total_seconds()
                if delta >= 0:
                    total_response_seconds += delta
                    response_count += 1
            except ValueError:
                continue

        average_response_time = "0s"
        if response_count:
            average_seconds = int(total_response_seconds / response_count)
            average_response_time = f"{average_seconds}s"

        return {
            "conversations": len(conversations),
            "messagesSent": outgoing_messages,
            "messagesReceived": incoming_messages,
            "openConversations": sum(1 for row in conversations if row["status"] == "open"),
            "averageResponseTime": average_response_time,
            "messagesByDay": [
                {"day": row["day"], "messages": row["messages"]} for row in messages_by_day
            ],
            "messagesByHour": [
                {"hour": row["hour"], "messages": row["messages"]} for row in messages_by_hour
            ],
            "activeUsers": active_users,
            "topClients": top_clients,
            "topQuestions": [
                {"question": row["question"], "count": row["count"]} for row in top_questions
            ],
        }
