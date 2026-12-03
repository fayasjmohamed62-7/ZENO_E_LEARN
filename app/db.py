import sqlite3
import json
from pathlib import Path
from typing import Generator
from app.config import settings

def get_connection() -> sqlite3.Connection:
    db_path = settings.resolved_database_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn

def init_db() -> None:
    conn = get_connection()
    try:
        with conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                selected_role TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS document_chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                page INTEGER,
                content TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tool_events (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                message_id TEXT NOT NULL,
                stage TEXT NOT NULL,
                tool_name TEXT,
                input_payload TEXT,
                output_payload TEXT,
                elapsed_ms REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
            CREATE INDEX IF NOT EXISTS idx_tool_events_msg ON tool_events(message_id);

            CREATE TABLE IF NOT EXISTS concept_nodes (
                id TEXT PRIMARY KEY,
                term TEXT NOT NULL UNIQUE,
                parent_topic TEXT NOT NULL DEFAULT 'General',
                micro_def TEXT NOT NULL DEFAULT '',
                mastery_status TEXT NOT NULL DEFAULT 'exploring',
                mastery_score REAL NOT NULL DEFAULT 0.3,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS concept_edges (
                id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relation TEXT NOT NULL DEFAULT 'relates_to',
                created_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES concept_nodes(id) ON DELETE CASCADE,
                FOREIGN KEY (target_id) REFERENCES concept_nodes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                question TEXT NOT NULL,
                selected_option TEXT NOT NULL,
                correct_option TEXT NOT NULL,
                confidence TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS misconceptions (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                concept TEXT NOT NULL,
                wrong_belief TEXT NOT NULL,
                correction TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS flashcards_deck (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                front TEXT NOT NULL,
                back TEXT NOT NULL,
                source_type TEXT NOT NULL DEFAULT 'manual',
                created_at TEXT NOT NULL
            );
            """)

            try:
                conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
                    chunk_id UNINDEXED,
                    document_id UNINDEXED,
                    content
                );
                """)
            except sqlite3.OperationalError:
                pass
    finally:
        conn.close()
