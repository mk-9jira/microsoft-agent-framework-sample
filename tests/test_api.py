import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


def make_mock_agent():
    agent = MagicMock()
    mock_thread = MagicMock()
    agent.get_new_thread = MagicMock(return_value=mock_thread)
    mock_result = MagicMock()
    mock_result.text = "これはテスト回答です。"
    agent.run = AsyncMock(return_value=mock_result)
    return agent


@pytest.fixture
def client():
    mock_agent = make_mock_agent()
    with patch("api.main.create_agent", return_value=mock_agent):
        with TestClient(__import__("api.main", fromlist=["app"]).app) as c:
            yield c


def test_create_session(client):
    response = client.post("/sessions")
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert len(data["session_id"]) > 0


def test_chat_with_valid_session(client):
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    response = client.post(
        f"/chat/{session_id}",
        json={"message": "最新のAIニュースを教えて"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "これはテスト回答です。"
    assert data["session_id"] == session_id
    assert isinstance(data["used_tools"], list)


def test_chat_with_invalid_session(client):
    response = client.post(
        "/chat/nonexistent-session-id",
        json={"message": "こんにちは"},
    )
    assert response.status_code == 404


def test_second_message_reuses_thread(client):
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    client.post(f"/chat/{session_id}", json={"message": "1回目"})
    client.post(f"/chat/{session_id}", json={"message": "2回目"})

    from api.main import _agent
    assert _agent.run.call_count == 2
    # get_new_thread は1回だけ呼ばれること（2回目はキャッシュされたスレッドを使う）
    assert _agent.get_new_thread.call_count == 1


def test_get_history_with_valid_session(client):
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    response = client.get(f"/chat/{session_id}/history")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert "messages" in data


def test_get_history_with_invalid_session(client):
    response = client.get("/chat/nonexistent-id/history")
    assert response.status_code == 404


def test_delete_session(client):
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    response = client.delete(f"/sessions/{session_id}")
    assert response.status_code == 200
    assert response.json()["session_id"] == session_id

    chat_resp = client.post(f"/chat/{session_id}", json={"message": "hello"})
    assert chat_resp.status_code == 404


def test_delete_nonexistent_session(client):
    response = client.delete("/sessions/nonexistent-id")
    assert response.status_code == 404
