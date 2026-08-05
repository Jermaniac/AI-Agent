import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional


class Database:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv(
            "DB_PATH",
            str(Path(__file__).resolve().parents[1] / "data" / "hospitality.db"),
        )
        self._ensure_parent_directory()
        self.init_db()

    def _ensure_parent_directory(self) -> None:
        directory = Path(self.db_path).parent
        directory.mkdir(parents=True, exist_ok=True)

    def init_db(self) -> None:
        with closing(self.get_connection()) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_number_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    opened_at TEXT NOT NULL,
                    last_activity_at TEXT NOT NULL,
                    closed_at TEXT,
                    total_messages INTEGER NOT NULL DEFAULT 0,
                    cost REAL NOT NULL DEFAULT 0.0,
                    summary TEXT,
                    summary_updated_at TEXT,
                    summary_message_count INTEGER NOT NULL DEFAULT 0,
                    user_facts TEXT,
                    created_at TEXT NOT NULL
                );

                PRAGMA table_info(conversations);
                """
            )

            columns = [row[1] for row in conn.execute("PRAGMA table_info(conversations)").fetchall()]
            if "summary" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN summary TEXT")
            if "summary_updated_at" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN summary_updated_at TEXT")
            if "summary_message_count" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN summary_message_count INTEGER NOT NULL DEFAULT 0")
            if "user_facts" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN user_facts TEXT")

            conn.executescript(
                """

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    direction TEXT NOT NULL CHECK(direction IN ('incoming', 'outgoing')),
                    sender TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    message_type TEXT NOT NULL DEFAULT 'text',
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
                );

                CREATE INDEX IF NOT EXISTS idx_conversations_last_activity ON conversations(last_activity_at);
                CREATE INDEX IF NOT EXISTS idx_messages_conversation_created ON messages(conversation_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_messages_direction ON messages(direction);
                CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
                """
            )

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn


database = Database()
