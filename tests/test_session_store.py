import pytest
from api.session_store import SessionStore


def test_create_returns_unique_session_ids():
    store = SessionStore()
    id1 = store.create()
    id2 = store.create()
    assert id1 != id2


def test_exists_returns_true_after_create():
    store = SessionStore()
    session_id = store.create()
    assert store.exists(session_id) is True


def test_exists_returns_false_for_unknown_id():
    store = SessionStore()
    assert store.exists("nonexistent-id") is False


def test_get_returns_none_before_set():
    store = SessionStore()
    session_id = store.create()
    assert store.get(session_id) is None


def test_set_and_get_session():
    store = SessionStore()
    session_id = store.create()
    mock_session = object()
    store.set(session_id, mock_session)
    assert store.get(session_id) is mock_session


def test_delete_removes_session():
    store = SessionStore()
    session_id = store.create()
    result = store.delete(session_id)
    assert result is True
    assert store.exists(session_id) is False


def test_delete_returns_false_for_unknown_id():
    store = SessionStore()
    result = store.delete("nonexistent-id")
    assert result is False
