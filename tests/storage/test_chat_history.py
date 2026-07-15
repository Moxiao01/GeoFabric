"""ChatHistoryStore 单元测试。"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.storage.chat_history import ChatHistoryStore


@pytest.fixture
def store(tmp_path: Path) -> ChatHistoryStore:
    db_path = tmp_path / "test_chat.db"
    return ChatHistoryStore(db_path)


def test_create_session(store: ChatHistoryStore) -> None:
    sid = store.create_session("测试会话")
    assert len(sid) == 12

    sessions = store.list_sessions()
    assert len(sessions) == 1
    assert sessions[0].title == "测试会话"
    assert sessions[0].message_count == 0


def test_add_and_get_messages(store: ChatHistoryStore) -> None:
    sid = store.create_session()

    store.add_message(sid, "user", "你好")
    store.add_message(sid, "agent", "你好！有什么可以帮您？")
    store.add_message(sid, "user", "帮我做缓冲区分析")

    messages = store.get_messages(sid)
    assert len(messages) == 3
    assert messages[0].role == "user"
    assert messages[0].content == "你好"
    assert messages[1].role == "agent"
    assert messages[2].content == "帮我做缓冲区分析"


def test_message_count(store: ChatHistoryStore) -> None:
    sid = store.create_session()
    assert store.get_message_count(sid) == 0

    store.add_message(sid, "user", "消息1")
    store.add_message(sid, "agent", "回复1")
    assert store.get_message_count(sid) == 2


def test_delete_session(store: ChatHistoryStore) -> None:
    sid = store.create_session("待删除")
    store.add_message(sid, "user", "消息")

    assert store.delete_session(sid) is True
    assert store.list_sessions() == []
    assert store.get_messages(sid) == []


def test_rename_session(store: ChatHistoryStore) -> None:
    sid = store.create_session("原标题")
    assert store.rename_session(sid, "新标题") is True

    sessions = store.list_sessions()
    assert sessions[0].title == "新标题"


def test_search_messages(store: ChatHistoryStore) -> None:
    sid = store.create_session()
    store.add_message(sid, "user", "对河流图层做缓冲区")
    store.add_message(sid, "agent", "已生成缓冲区代码")
    store.add_message(sid, "user", "查看结果")

    results = store.search_messages("缓冲区")
    assert len(results) == 2

    results = store.search_messages("不存在的内容")
    assert len(results) == 0


def test_list_sessions_ordering(store: ChatHistoryStore) -> None:
    sid1 = store.create_session("会话1")
    sid2 = store.create_session("会话2")

    sessions = store.list_sessions()
    assert sessions[0].id == sid2
    assert sessions[1].id == sid1


def test_message_metadata(store: ChatHistoryStore) -> None:
    sid = store.create_session()
    store.add_message(sid, "user", "测试", metadata={"tool": "buffer"})

    messages = store.get_messages(sid)
    assert messages[0].metadata == {"tool": "buffer"}


def test_message_to_dict(store: ChatHistoryStore) -> None:
    sid = store.create_session()
    store.add_message(sid, "user", "字典测试")

    messages = store.get_messages(sid)
    d = messages[0].to_dict()
    assert "id" in d
    assert "session_id" in d
    assert "role" in d
    assert "content" in d
    assert "metadata" in d
    assert "created_at" in d
