import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.dashboard_service import DashboardService


def test_metrics_are_calculated_from_events():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        service = DashboardService(db_path=db_path)

        service.record_message(
            conversation_id="conv-1",
            direction="incoming",
            content="Hola",
            sender="client-a",
            recipient="bot",
            timestamp="2026-07-16T10:00:00",
        )
        service.record_message(
            conversation_id="conv-1",
            direction="outgoing",
            content="Hola, ¿en qué te ayudo?",
            sender="bot",
            recipient="client-a",
            timestamp="2026-07-16T10:01:00",
        )
        service.record_message(
            conversation_id="conv-2",
            direction="incoming",
            content="¿Tienen parking?",
            sender="client-b",
            recipient="bot",
            timestamp="2026-07-16T12:00:00",
        )

        metrics = service.get_dashboard_metrics()

        assert metrics["conversations"] == 2
        assert metrics["messagesSent"] == 1
        assert metrics["messagesReceived"] == 2
        assert metrics["openConversations"] == 2
        assert metrics["activeUsers"] == 2
        assert metrics["messagesByDay"][0]["messages"] >= 1
        assert metrics["topQuestions"][0]["question"] == "¿Tienen parking?"
