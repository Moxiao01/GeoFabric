"""对话历史持久化 — SQLite 存储。"""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from src.core.logging import get_logger

logger = get_logger("storage.chat_history")

MessageRole = Literal["user", "agent", "system", "error"]


@dataclass(frozen=True)
class ChatMessage:
    """单条聊天消息。"""
    id: str
    session_id: str
    role: MessageRole
    content: str
    metadata: dict
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class ChatSession:
    """对话会话。"""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class ChatHistoryStore:
    """SQLite 对话历史存储。"""

    _DDL = """
    CREATE TABLE IF NOT EXISTS chat_sessions (
        id          TEXT PRIMARY KEY,
        title       TEXT NOT NULL DEFAULT '新对话',
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS chat_messages (
        id          TEXT PRIMARY KEY,
        session_id  TEXT NOT NULL,
        role        TEXT NOT NULL,
        content     TEXT NOT NULL,
        metadata    TEXT NOT NULL DEFAULT '{}',
        created_at  TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_messages_session ON chat_messages(session_id);
    CREATE INDEX IF NOT EXISTS idx_messages_created ON chat_messages(created_at);
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path is None:
            db_path = Path("./workspace/chat_history.db")
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(self._DDL)
        self._conn.commit()
        logger.info("ChatHistoryStore 已初始化: %s", self._db_path)

    def close(self) -> None:
        self._conn.close()

    # ── Session CRUD ──

    def create_session(self, title: str = "新对话") -> str:
        """创建新会话，返回 session_id。"""
        now = _utc_now()
        session_id = uuid.uuid4().hex[:12]
        self._conn.execute(
            "INSERT INTO chat_sessions (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (session_id, title, now, now),
        )
        self._conn.commit()
        logger.info("会话已创建: %s", session_id)
        return session_id

    def list_sessions(self, limit: int = 50) -> list[ChatSession]:
        """列出最近会话。"""
        rows = self._conn.execute(
            """
            SELECT s.id, s.title, s.created_at, s.updated_at,
                   COUNT(m.id) AS msg_count
            FROM chat_sessions s
            LEFT JOIN chat_messages m ON m.session_id = s.id
            GROUP BY s.id
            ORDER BY s.updated_at DESC, s.rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            ChatSession(id=r[0], title=r[1], created_at=r[2], updated_at=r[3], message_count=r[4])
            for r in rows
        ]

    def delete_session(self, session_id: str) -> bool:
        """删除会话及其消息。"""
        cursor = self._conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
        self._conn.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("会话已删除: %s", session_id)
        return deleted

    def rename_session(self, session_id: str, new_title: str) -> bool:
        """重命名会话。"""
        cursor = self._conn.execute(
            "UPDATE chat_sessions SET title = ?, updated_at = ? WHERE id = ?",
            (new_title, _utc_now(), session_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    # ── Message CRUD ──

    def add_message(
        self,
        session_id: str,
        role: MessageRole,
        content: str,
        metadata: dict | None = None,
    ) -> str:
        """添加消息，返回 message_id。"""
        now = _utc_now()
        msg_id = uuid.uuid4().hex[:12]
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        self._conn.execute(
            "INSERT INTO chat_messages (id, session_id, role, content, metadata, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (msg_id, session_id, role, content, meta_json, now),
        )
        self._conn.execute(
            "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
            (now, session_id),
        )
        self._conn.commit()
        return msg_id

    def get_messages(self, session_id: str, limit: int = 200) -> list[ChatMessage]:
        """获取会话消息。"""
        rows = self._conn.execute(
            "SELECT id, session_id, role, content, metadata, created_at "
            "FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        return [
            ChatMessage(
                id=r[0],
                session_id=r[1],
                role=r[2],
                content=r[3],
                metadata=json.loads(r[4]),
                created_at=r[5],
            )
            for r in rows
        ]

    def get_message_count(self, session_id: str) -> int:
        """获取会话消息数量。"""
        row = self._conn.execute(
            "SELECT COUNT(*) FROM chat_messages WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        return row[0] if row else 0

    def search_messages(self, query: str, limit: int = 50) -> list[ChatMessage]:
        """全文搜索消息内容。"""
        rows = self._conn.execute(
            "SELECT id, session_id, role, content, metadata, created_at "
            "FROM chat_messages WHERE content LIKE ? ORDER BY created_at DESC LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [
            ChatMessage(
                id=r[0],
                session_id=r[1],
                role=r[2],
                content=r[3],
                metadata=json.loads(r[4]),
                created_at=r[5],
            )
            for r in rows
        ]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")
