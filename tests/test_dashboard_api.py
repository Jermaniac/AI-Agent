import os
import sys
import tempfile
from pathlib import Path

# Add project root to Python path
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from fastapi.testclient import TestClient
from main import app


def test_seed_and_list_endpoints():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        os.environ["DB_PATH"] = db_path
        
        # Clear any cached modules that might cause issues
        modules_to_clear = [k for k in sys.modules.keys() if k.startswith('app')]
        for module in modules_to_clear:
            del sys.modules[module]
        
        # Import fresh modules
        from app.db.database import init_db
        from app.services.dashboard_service import DashboardService
        
        # Initialize database
        init_db(db_path)
        
        client = TestClient(app)

        response = client.post("/dashboard/seed")
        assert response.status_code == 200
        data = response.json()
        assert data["inserted_messages"] >= 2

        metrics_response = client.get("/dashboard/metrics")
        assert metrics_response.status_code == 200
        metrics = metrics_response.json()
        assert metrics["conversations"] >= 1
        assert set(metrics.keys()) == {
            "conversations",
            "messagesSent",
            "messagesReceived",
            "openConversations",
            "averageResponseTime",
            "messagesByDay",
            "messagesByHour",
            "activeUsers",
            "topClients",
            "topQuestions",
        }
        assert isinstance(metrics["averageResponseTime"], str)
        assert isinstance(metrics["messagesByDay"], list)
        assert isinstance(metrics["topClients"], list)
        assert isinstance(metrics["topQuestions"], list)

        conversations_response = client.get("/dashboard/conversations")
        assert conversations_response.status_code == 200
        conversations = conversations_response.json()
        assert len(conversations) >= 1