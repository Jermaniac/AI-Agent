import importlib
import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_webhook_persists_incoming_message_even_if_reply_fails():
    tmpdir = tempfile.mkdtemp()
    db_path = os.path.join(tmpdir, "webhook.db")
    os.environ["DB_PATH"] = db_path

    try:
        import app.db.database as db_module
        import app.services.dashboard_service as dashboard_service_module
        import app.services.ai_service as ai_service_module
        import app.services.whatsapp_service as whatsapp_service_module

        importlib.reload(db_module)
        importlib.reload(dashboard_service_module)
        importlib.reload(ai_service_module)
        importlib.reload(whatsapp_service_module)

        whatsapp_service_module.ai_service.ask = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom"))
        whatsapp_service_module.WhatsAppClient.send_message = lambda *args, **kwargs: None

        service = whatsapp_service_module.WhatsAppService()
        payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "+5491112345678",
                                        "timestamp": "1712000000",
                                        "type": "text",
                                        "text": {"body": "Hola, necesito ayuda"},
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }

        service.process_webhook(payload)

        with service.dashboard_service.db.get_connection() as conn:
            messages = conn.execute("SELECT direction, content FROM messages ORDER BY id").fetchall()
            conversations = conn.execute("SELECT conversation_id, phone_number_id FROM conversations").fetchall()

        assert len(messages) == 2
        assert messages[0]["direction"] == "incoming"
        assert messages[0]["content"] == "Hola, necesito ayuda"
        assert len(conversations) == 1
    finally:
        try:
            os.remove(db_path)
        except (FileNotFoundError, PermissionError):
            pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass
