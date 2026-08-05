import os
import sqlite3
import sys
import tempfile
from pathlib import Path

# Add project root to Python path
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

def test_memory_service_reads_from_database_and_rag_is_skipped_for_greetings():
    tmpdir = tempfile.mkdtemp()
    db_path = os.path.join(tmpdir, "ai.db")
    os.environ["DB_PATH"] = db_path

    try:
        # Direct imports without reload for better reliability
        from app.db.database import init_db, get_db
        from app.services.memory_service import MemoryService
        from app.services.ai_service import should_use_rag

        # Initialize database
        init_db(db_path)
        
        memory = MemoryService(db_path=db_path)
        conversation_id = memory.get_or_create_conversation("+5491111")
        memory.add_message(conversation_id, "incoming", "Hola")
        memory.add_message(conversation_id, "outgoing", "Hola, ¿qué tal?")

        history = memory.get_memory(conversation_id, limit=4)
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"

        assert should_use_rag("Hola") is False
        assert should_use_rag("¿Tienen parking?") is True
    finally:
        try:
            os.remove(db_path)
        except (FileNotFoundError, PermissionError):
            pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


def test_init_db_adds_summary_columns_to_existing_conversations_table():
    tmpdir = tempfile.mkdtemp()
    db_path = os.path.join(tmpdir, "migrate.db")
    os.environ["DB_PATH"] = db_path

    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT UNIQUE NOT NULL,
            phone_number_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            opened_at TEXT NOT NULL,
            last_activity_at TEXT NOT NULL,
            closed_at TEXT,
            total_messages INTEGER NOT NULL DEFAULT 0,
            cost REAL NOT NULL DEFAULT 0.0,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

    try:
        # Direct import instead of reload
        from app.db.database import init_db
        
        init_db(db_path)

        conn = sqlite3.connect(db_path)
        columns = [row[1] for row in conn.execute("PRAGMA table_info(conversations)")]
        assert "summary" in columns
        assert "summary_updated_at" in columns
        assert "user_facts" in columns
        assert "summary_message_count" in columns
        conn.close()
    finally:
        try:
            os.remove(db_path)
        except (FileNotFoundError, PermissionError):
            pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass