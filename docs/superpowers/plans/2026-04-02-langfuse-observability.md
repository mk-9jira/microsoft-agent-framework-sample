# Langfuse Cloud Observability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** エージェントの LLM 呼び出しとツール実行を Langfuse Cloud でトレースし、セッション単位でグルーピングする。

**Architecture:** `@observe()` デコレータで `chat` エンドポイントと `tavily_search` をラップしてトレースツリーを構築。`wrap_openai()` で OpenAI クライアントをラップし、Generation（LLM 呼び出し）を自動キャプチャ。Langfuse の `session_id` に FastAPI のセッション ID をマッピング。

**Tech Stack:** langfuse (Python SDK), agent-framework, FastAPI, OpenAI

**Spec:** `docs/superpowers/specs/2026-04-02-langfuse-observability-design.md`

---

## File Structure

| Action | File | Responsibility |
|--------|------|----------------|
| Modify | `requirements.txt` | `langfuse` パッケージ追加 |
| Modify | `.env.example` | Langfuse 環境変数のテンプレート追加 |
| Modify | `api/agent.py` | `tavily_search` に `@observe()`、OpenAI クライアントを `wrap_openai()` でラップ |
| Modify | `api/main.py` | `chat` に `@observe()`、session_id 紐付け、shutdown 時に `flush()` |

変更しないファイル: `api/session_store.py`, `frontend/app.py`, テストファイル

---

### Task 1: Langfuse 依存関係と環境変数テンプレートを追加

**Files:**
- Modify: `requirements.txt`
- Modify: `.env.example`

- [ ] **Step 1: `requirements.txt` に langfuse を追加**

`requirements.txt` の末尾に以下を追加:

```
langfuse>=2.0.0
```

- [ ] **Step 2: `.env.example` に Langfuse 環境変数を追加**

`.env.example` の末尾に以下を追加:

```
# Langfuse Cloud Observability（任意）
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_HOST=https://cloud.langfuse.com
```

- [ ] **Step 3: uv で venv を作成し依存関係をインストール**

```bash
uv venv
uv pip install -r requirements.txt
```

`uv venv` はプロジェクトルートに `.venv/` を作成する（`.gitignore` に登録済み）。以降のコマンドは全て `.venv` の Python を使用する。

- [ ] **Step 4: コミット**

```bash
git add requirements.txt .env.example
git commit -m "chore: add langfuse dependency and env template"
```

---

### Task 2: `api/agent.py` に Langfuse トレースを統合

**Files:**
- Modify: `api/agent.py`

- [ ] **Step 1: import を追加**

`api/agent.py` の先頭に以下の import を追加:

```python
from langfuse.decorators import observe
from langfuse.openai import AsyncOpenAI
```

既存の import はそのまま残す。

- [ ] **Step 2: `tavily_search` に `@observe()` デコレータを付与**

`tavily_search` 関数の定義を以下のように変更:

```python
@observe()
async def tavily_search(
    query: Annotated[str, Field(description="検索クエリ文字列")],
) -> str:
```

関数の本体は変更しない。`@observe()` により、この関数の実行がトレース内のスパンとして記録される。

- [ ] **Step 3: `create_agent()` で Langfuse ラップ済み OpenAI クライアントを使用**

`create_agent()` 関数を以下のように変更:

```python
def create_agent() -> Any:
    client = OpenAIChatClient(async_client=AsyncOpenAI())
    return client.create_agent(
        name="ResearchAgent",
        instructions=(
            "あなたは情報収集の専門家です。\n"
            "ユーザーの質問に答えるため、必要に応じて Web 検索を行ってください。\n"
            "回答は日本語で、簡潔かつ正確に述べてください。"
        ),
        tools=[tavily_search],
    )
```

`from langfuse.openai import AsyncOpenAI` は Langfuse がラップ済みの `AsyncOpenAI` クラスを返す。これにより `@observe()` スコープ内で行われた全ての OpenAI API 呼び出しが自動的に Generation として記録される。

- [ ] **Step 4: 既存テストが通ることを確認**

Run: `uv run pytest tests/test_agent.py -v`
Expected: 全テスト PASS（`@observe()` は関数の振る舞いを変えない。テストは `OpenAIChatClient` をモックしているため `AsyncOpenAI` の変更も影響しない）

- [ ] **Step 5: コミット**

```bash
git add api/agent.py
git commit -m "feat: add Langfuse tracing to agent and tavily_search"
```

---

### Task 3: `api/main.py` に Langfuse トレースを統合

**Files:**
- Modify: `api/main.py`

- [ ] **Step 1: import を追加**

`api/main.py` の先頭に以下の import を追加:

```python
from langfuse.decorators import langfuse_context, observe
```

- [ ] **Step 2: `chat` エンドポイントに `@observe()` を付与し session_id を紐付け**

`chat` 関数を以下のように変更:

```python
@app.post("/chat/{session_id}", response_model=ChatResponse)
@observe()
async def chat(session_id: str, request: ChatRequest):
    langfuse_context.update_current_trace(session_id=session_id)

    if not store.exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    thread = store.get(session_id)
    if thread is None:
        thread = _agent.get_new_thread()
        store.set(session_id, thread)

    used_tools: list[str] = []
    result = await _agent.run(
        request.message,
        thread=thread,
        middleware=[ToolTrackingMiddleware(used_tools)],
    )

    return ChatResponse(
        reply=result.text,
        session_id=session_id,
        used_tools=used_tools,
    )
```

変更点は2箇所: `@observe()` デコレータの追加と、関数冒頭の `langfuse_context.update_current_trace(session_id=session_id)` の追加。これにより、このトレースが Langfuse ダッシュボード上でセッション ID と紐付けられる。

- [ ] **Step 3: `lifespan` に shutdown 時の `flush()` を追加**

`lifespan` 関数を以下のように変更:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _agent
    _agent = create_agent()
    yield
    langfuse_context.flush()
```

`langfuse_context.flush()` はバッファに残っているトレースデータを Langfuse Cloud に確実に送信してからシャットダウンする。

- [ ] **Step 4: 既存テストが通ることを確認**

Run: `uv run pytest tests/test_api.py -v`
Expected: 全テスト PASS（`@observe()` は関数の振る舞いを変えない。テストでは `create_agent` がモックされているため Langfuse の初期化も影響しない）

- [ ] **Step 5: 全テストを実行して回帰がないことを確認**

Run: `uv run pytest tests/ -v`
Expected: 全テスト PASS

- [ ] **Step 6: コミット**

```bash
git add api/main.py
git commit -m "feat: add Langfuse tracing to chat endpoint with session tracking"
```

---

### Task 4: 動作確認

- [ ] **Step 1: `.env` に Langfuse の認証情報を設定**

ユーザーに `.env` ファイルに以下の値を設定してもらう:

```
LANGFUSE_PUBLIC_KEY=<実際の公開鍵>
LANGFUSE_SECRET_KEY=<実際の秘密鍵>
LANGFUSE_HOST=https://cloud.langfuse.com
```

- [ ] **Step 2: サーバーを起動してチャットを実行**

Run: `uv run uvicorn api.main:app --reload`

別ターミナルで:

```bash
# セッション作成
curl -X POST http://localhost:8000/sessions

# チャット送信（session_id は上のレスポンスから取得）
curl -X POST http://localhost:8000/chat/<session_id> \
  -H "Content-Type: application/json" \
  -d '{"message": "最新のAIニュースを教えて"}'
```

- [ ] **Step 3: Langfuse ダッシュボードでトレースを確認**

https://cloud.langfuse.com でプロジェクトを開き、以下を確認:
- トレースが作成されている
- session_id でグルーピングされている
- Generation（LLM 呼び出し）にトークン数、モデル名、入出力が記録されている
- Span として `tavily_search` が記録されている（ツールが使われた場合）
