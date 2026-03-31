# Microsoft Agent Framework AI Research Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Microsoft Agent Framework (Python) を使って、Tavily Web 検索機能付きのマルチターン会話 AI エージェントを FastAPI + Streamlit で構築する。

**Architecture:** OpenAIChatClient でエージェントを初期化し、Tavily 検索を Function Tool として登録する。FastAPI がエージェントのセッション管理と API を担い、Streamlit がチャット UI として FastAPI を呼び出す。セッションはオンメモリ辞書で管理する。

**Tech Stack:** agent-framework (Microsoft Agent Framework, Python), OpenAI Chat Completions API, Tavily Python SDK, FastAPI, Streamlit, httpx, pytest, pytest-asyncio

---

## File Structure

| ファイル | 役割 |
|---------|------|
| `requirements.txt` | 依存ライブラリ一覧 |
| `.env.example` | 環境変数テンプレート |
| `.gitignore` | `.env` 等を除外 |
| `api/__init__.py` | パッケージ初期化（空） |
| `api/session_store.py` | オンメモリのセッション管理クラス |
| `api/agent.py` | Tavily ツール定義、`create_agent()` ファクトリ |
| `api/main.py` | FastAPI アプリ、lifespan、4つのエンドポイント |
| `frontend/app.py` | Streamlit チャット UI |
| `tests/__init__.py` | テストパッケージ初期化（空） |
| `tests/test_session_store.py` | SessionStore ユニットテスト |
| `tests/test_api.py` | FastAPI エンドポイントテスト（エージェントをモック） |

---

## Task 1: プロジェクトのスキャフォールディング

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `api/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: requirements.txt を作成する**

```
agent-framework>=0.1.0b1
openai>=1.50.0
tavily-python>=0.5.0
fastapi>=0.115.0
uvicorn>=0.30.0
streamlit>=1.40.0
httpx>=0.27.0
python-dotenv>=1.0.0
pytest>=8.0.0
pytest-asyncio>=0.24.0
```

- [ ] **Step 2: .env.example を作成する**

```
OPENAI_API_KEY=your-openai-api-key
OPENAI_CHAT_MODEL_ID=gpt-4o-mini
TAVILY_API_KEY=your-tavily-api-key
```

- [ ] **Step 3: .gitignore を作成する**

```
.env
__pycache__/
*.pyc
.pytest_cache/
*.egg-info/
dist/
build/
.venv/
```

- [ ] **Step 4: パッケージ初期化ファイルを作成する**

`api/__init__.py` と `tests/__init__.py` を空ファイルとして作成する。

```bash
touch api/__init__.py tests/__init__.py
```

- [ ] **Step 5: .env を作成して API キーを設定する**

`.env.example` をコピーして `.env` を作成し、実際の API キーを入力する。

```bash
cp .env.example .env
# エディタで OPENAI_API_KEY と TAVILY_API_KEY を記入する
```

- [ ] **Step 6: uv で仮想環境を作成して依存ライブラリをインストールする**

```bash
uv venv .venv
uv pip install -r requirements.txt
```

Expected: `.venv/` ディレクトリが作成され、エラーなくインストール完了。
`uv pip show agent-framework` でバージョンが表示されること。

以降のコマンドはすべてこの venv 内で実行する:
```bash
source .venv/bin/activate  # Linux/macOS
# または
.venv\Scripts\activate     # Windows
```

- [ ] **Step 7: .gitignore に .venv を追加する**

Step 3 で作成した `.gitignore` に以下を追記する:

```
.venv/
```

- [ ] **Step 8: コミットする**

```bash
git add requirements.txt .env.example .gitignore api/__init__.py tests/__init__.py
git commit -m "feat: add project scaffolding with uv venv"
```

---

## Task 2: SessionStore の実装（TDD）

**Files:**
- Create: `tests/test_session_store.py`
- Create: `api/session_store.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_session_store.py`:

```python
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
```

- [ ] **Step 2: テストを実行して失敗することを確認する**

```bash
pytest tests/test_session_store.py -v
```

Expected: `ModuleNotFoundError: No module named 'api.session_store'`

- [ ] **Step 3: SessionStore を実装する**

`api/session_store.py`:

```python
import uuid
from typing import Any


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Any] = {}

    def create(self) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = None
        return session_id

    def exists(self, session_id: str) -> bool:
        return session_id in self._sessions

    def get(self, session_id: str) -> Any | None:
        return self._sessions.get(session_id)

    def set(self, session_id: str, session: Any) -> None:
        self._sessions[session_id] = session

    def delete(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False
```

- [ ] **Step 4: テストを実行して全て通ることを確認する**

```bash
pytest tests/test_session_store.py -v
```

Expected: 7 passed

- [ ] **Step 5: コミットする**

```bash
git add api/session_store.py tests/test_session_store.py
git commit -m "feat: add in-memory SessionStore with TDD"
```

---

## Task 3: Agent & Tavily ツールの実装（TDD）

**Files:**
- Create: `api/agent.py`
- Create: `tests/test_agent.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_agent.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def test_create_agent_returns_agent():
    """create_agent() がエージェントオブジェクトを返すことを確認する"""
    mock_agent = MagicMock()
    mock_client = MagicMock()
    mock_client.as_agent.return_value = mock_agent

    with patch("api.agent.OpenAIChatClient", return_value=mock_client):
        from api.agent import create_agent
        agent = create_agent()

    mock_client.as_agent.assert_called_once()
    call_kwargs = mock_client.as_agent.call_args.kwargs
    assert call_kwargs["name"] == "ResearchAgent"
    assert "tavily_search" in str(call_kwargs["tools"])
    assert agent is mock_agent


@pytest.mark.asyncio
async def test_tavily_search_formats_results():
    """tavily_search ツールが検索結果を整形して返すことを確認する"""
    from unittest.mock import MagicMock
    from api.agent import tavily_search

    mock_ctx = MagicMock()
    used_tools: list[str] = []
    mock_ctx.kwargs = {"used_tools": used_tools}

    mock_results = {
        "results": [
            {
                "title": "AIニュース",
                "url": "https://example.com/ai",
                "content": "最新の AI 動向について",
            }
        ]
    }

    with patch("api.agent._tavily_client") as mock_tavily:
        mock_tavily.search.return_value = mock_results
        result = await tavily_search("AI ニュース", mock_ctx)

    assert "AIニュース" in result
    assert "https://example.com/ai" in result
    assert "最新の AI 動向" in result
    assert "tavily_search" in used_tools


@pytest.mark.asyncio
async def test_tavily_search_handles_empty_results():
    """検索結果が空の場合にメッセージを返すことを確認する"""
    from unittest.mock import MagicMock
    from api.agent import tavily_search

    mock_ctx = MagicMock()
    mock_ctx.kwargs = {"used_tools": []}

    with patch("api.agent._tavily_client") as mock_tavily:
        mock_tavily.search.return_value = {"results": []}
        result = await tavily_search("unknown query", mock_ctx)

    assert "見つかりませんでした" in result
```

- [ ] **Step 2: テストを実行して失敗することを確認する**

```bash
pytest tests/test_agent.py -v
```

Expected: `ModuleNotFoundError: No module named 'api.agent'`

- [ ] **Step 3: api/agent.py を実装する**

`api/agent.py`:

```python
import os
from typing import Annotated, Any

from agent_framework import FunctionInvocationContext, tool
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv
from pydantic import Field
from tavily import TavilyClient

load_dotenv()

_tavily_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])


@tool
async def tavily_search(
    query: Annotated[str, Field(description="検索クエリ文字列")],
    ctx: FunctionInvocationContext,
) -> str:
    """Web を検索して最新情報を取得する"""
    used_tools: list[str] = ctx.kwargs.get("used_tools", [])
    results = _tavily_client.search(query, max_results=3)

    lines: list[str] = []
    for r in results.get("results", []):
        lines.append(
            f"タイトル: {r['title']}\nURL: {r['url']}\n概要: {r['content']}\n"
        )

    if not lines:
        return "検索結果が見つかりませんでした。"

    used_tools.append("tavily_search")
    return "\n".join(lines)


def create_agent() -> Any:
    client = OpenAIChatClient()
    return client.as_agent(
        name="ResearchAgent",
        instructions=(
            "あなたは情報収集の専門家です。\n"
            "ユーザーの質問に答えるため、必要に応じて Web 検索を行ってください。\n"
            "回答は日本語で、簡潔かつ正確に述べてください。"
        ),
        tools=[tavily_search],
    )
```

- [ ] **Step 4: テストを実行して全て通ることを確認する**

```bash
pytest tests/test_agent.py -v
```

Expected: 3 passed

- [ ] **Step 5: コミットする**

```bash
git add api/agent.py tests/test_agent.py
git commit -m "feat: add ResearchAgent with Tavily search tool"
```

---

## Task 4: FastAPI エンドポイントの実装（TDD）

**Files:**
- Create: `api/main.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_api.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


def make_mock_agent():
    agent = MagicMock()
    mock_session = MagicMock()
    agent.create_session = AsyncMock(return_value=mock_session)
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
    # セッションを作成
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    # メッセージを送信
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


def test_second_message_reuses_session(client):
    session_resp = client.post("/sessions")
    session_id = session_resp.json()["session_id"]

    client.post(f"/chat/{session_id}", json={"message": "1回目"})
    client.post(f"/chat/{session_id}", json={"message": "2回目"})

    # 同じセッション内で2回 run が呼ばれていること
    from api.main import _agent
    assert _agent.run.call_count == 2
    # create_session は1回だけ呼ばれること（2回目はキャッシュを使う）
    assert _agent.create_session.call_count == 1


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

    # 削除後はチャットできない
    chat_resp = client.post(f"/chat/{session_id}", json={"message": "hello"})
    assert chat_resp.status_code == 404


def test_delete_nonexistent_session(client):
    response = client.delete("/sessions/nonexistent-id")
    assert response.status_code == 404
```

- [ ] **Step 2: テストを実行して失敗することを確認する**

```bash
pytest tests/test_api.py -v
```

Expected: `ModuleNotFoundError: No module named 'api.main'`

- [ ] **Step 3: api/main.py を実装する**

`api/main.py`:

```python
from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from api.agent import create_agent
from api.session_store import SessionStore

load_dotenv()

store = SessionStore()
_agent: Any = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _agent
    _agent = create_agent()
    yield


app = FastAPI(title="AI Research Agent API", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    used_tools: list[str]


class SessionResponse(BaseModel):
    session_id: str


@app.post("/sessions", response_model=SessionResponse)
async def create_session():
    session_id = store.create()
    return SessionResponse(session_id=session_id)


@app.post("/chat/{session_id}", response_model=ChatResponse)
async def chat(session_id: str, request: ChatRequest):
    if not store.exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    session = store.get(session_id)
    if session is None:
        session = await _agent.create_session()
        store.set(session_id, session)

    used_tools: list[str] = []
    result = await _agent.run(
        request.message,
        session=session,
        function_invocation_kwargs={"used_tools": used_tools},
    )

    return ChatResponse(
        reply=result.text,
        session_id=session_id,
        used_tools=used_tools,
    )


@app.get("/chat/{session_id}/history")
async def get_history(session_id: str):
    if not store.exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": session_id, "messages": []}


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    if not store.delete(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "deleted", "session_id": session_id}
```

- [ ] **Step 4: テストを実行して全て通ることを確認する**

```bash
pytest tests/test_api.py -v
```

Expected: 8 passed

- [ ] **Step 5: コミットする**

```bash
git add api/main.py tests/test_api.py
git commit -m "feat: add FastAPI endpoints for agent session management"
```

---

## Task 5: Streamlit フロントエンドの実装

**Files:**
- Create: `frontend/app.py`

- [ ] **Step 1: frontend/app.py を実装する**

`frontend/app.py`:

```python
import httpx
import streamlit as st

API_URL = "http://localhost:8000"


def create_session() -> str:
    resp = httpx.post(f"{API_URL}/sessions", timeout=10.0)
    resp.raise_for_status()
    return resp.json()["session_id"]


def send_message(session_id: str, message: str) -> dict:
    resp = httpx.post(
        f"{API_URL}/chat/{session_id}",
        json={"message": message},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()


st.title("AI Research Agent")

# セッション初期化
if "session_id" not in st.session_state:
    try:
        st.session_state.session_id = create_session()
    except Exception as e:
        st.error(f"FastAPI サーバーに接続できません: {e}\n`uvicorn api.main:app` を起動してください。")
        st.stop()
    st.session_state.messages = []

# ヘッダー: セッション情報 + リセットボタン
col1, col2 = st.columns([4, 1])
with col1:
    st.caption(f"Session: `{st.session_state.session_id[:8]}...`")
with col2:
    if st.button("新しい会話を開始", use_container_width=True):
        st.session_state.session_id = create_session()
        st.session_state.messages = []
        st.rerun()

# 会話履歴を表示
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("used_tools"):
            st.caption("🔍 Web 検索を使用しました")

# チャット入力
if prompt := st.chat_input("メッセージを入力..."):
    # ユーザーメッセージを表示・保存
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # エージェント応答を取得（スピナー表示）
    with st.chat_message("assistant"):
        with st.spinner("考え中..."):
            try:
                response = send_message(st.session_state.session_id, prompt)
                reply = response["reply"]
                used_tools = response.get("used_tools", [])
            except Exception as e:
                reply = f"エラーが発生しました: {e}"
                used_tools = []

        st.markdown(reply)
        if used_tools:
            st.caption("🔍 Web 検索を使用しました")

    # アシスタントメッセージを保存
    st.session_state.messages.append(
        {"role": "assistant", "content": reply, "used_tools": used_tools}
    )
```

- [ ] **Step 2: スクリーンショット保存ディレクトリを作成し .gitignore に追加する**

```bash
mkdir -p screenshots
```

`.gitignore` に以下を追記する:

```
screenshots/
```

- [ ] **Step 3: FastAPI サーバーを起動する（別ターミナル）**

```bash
source .venv/bin/activate
uvicorn api.main:app --reload --port 8000
```

Expected: `Application startup complete.` が表示される。

- [ ] **Step 4: Streamlit を起動する（別ターミナル）**

```bash
source .venv/bin/activate
streamlit run frontend/app.py
```

Expected: ブラウザが `http://localhost:8501` で開く。

- [ ] **Step 5: agent-browser スキルで動作を確認する**

`superpowers:agent-browser` スキルを起動して以下のシナリオを自動実行し、各ステップのスクリーンショットを `screenshots/` に保存する:

```
agent-browser で http://localhost:8501 を開き、以下を順に実施してスクリーンショットを保存してください:

1. 初期表示を確認: screenshots/01_initial.png
   - セッション ID が表示されていること
   - チャット入力欄があること

2. 1回目のメッセージを送信: screenshots/02_first_message.png
   - 入力: 「最新の生成AI トレンドを教えてください」
   - スピナー表示中: screenshots/02a_spinner.png
   - 回答受信後: screenshots/02b_reply.png
   - 「🔍 Web 検索を使用しました」が表示されていること

3. マルチターンを確認: screenshots/03_multi_turn.png
   - 入力: 「その中で最も注目されている技術を1つ教えてください」
   - 前の会話を踏まえた回答が来ること: screenshots/03_reply.png

4. 新しい会話を開始: screenshots/04_new_session.png
   - 「新しい会話を開始」ボタンをクリック
   - 会話履歴がリセットされること
   - セッション ID が変わること
```

- [ ] **Step 6: コミットする（スクリーンショットは除外）**

```bash
git add frontend/app.py .gitignore
git commit -m "feat: add Streamlit chat UI with spinner and session management"
```

---

## Task 6: 全テストの確認と最終コミット

- [ ] **Step 1: 全テストをまとめて実行する**

```bash
pytest tests/ -v
```

Expected: 全テスト PASSED（test_session_store, test_agent, test_api）

- [ ] **Step 2: 最終コミット**

```bash
git add -A
git commit -m "feat: complete Microsoft Agent Framework research agent implementation"
```

---

## 起動手順まとめ（完成後）

```bash
# 1. 環境変数を設定（初回のみ）
cp .env.example .env
# .env に OPENAI_API_KEY と TAVILY_API_KEY を記入

# 2. uv で venv を作成して依存ライブラリをインストール（初回のみ）
uv venv .venv
uv pip install -r requirements.txt

# 3. venv を有効化
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# 4. FastAPI サーバーを起動（ターミナル 1）
uvicorn api.main:app --reload --port 8000

# 5. Streamlit を起動（ターミナル 2）
streamlit run frontend/app.py

# 6. ブラウザで http://localhost:8501 を開く
```
