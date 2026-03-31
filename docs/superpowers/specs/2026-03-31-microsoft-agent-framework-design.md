# Microsoft Agent Framework — AI リサーチエージェント 設計書

**作成日:** 2026-03-31
**目的:** Microsoft Agent Framework (Python) の学習・動作検証
**ステータス:** 承認済み

---

## 概要

Microsoft Agent Framework を用いて、Web 検索機能（Tavily）を持つマルチターン会話 AI エージェントを構築する。FastAPI バックエンドと Streamlit フロントエンドをローカル環境で動作させ、SDK のコアコンセプト（Agent・Session・Tool）を実践的に学ぶ。

---

## アーキテクチャ

```
┌─────────────────┐         HTTP          ┌──────────────────────────────┐
│   Streamlit UI  │ ◄──────────────────► │        FastAPI Server         │
│  (port 8501)    │   /chat, /sessions    │        (port 8000)            │
└─────────────────┘                       │                               │
                                          │  ┌─────────────────────────┐ │
                                          │  │   Agent Framework        │ │
                                          │  │  ┌──────────────────┐   │ │
                                          │  │  │   AIAgent         │   │ │
                                          │  │  │  + Session (state)│   │ │
                                          │  │  │  + TavilyTool     │   │ │
                                          │  │  └──────────────────┘   │ │
                                          │  └─────────────────────────┘ │
                                          │                               │
                                          │          ▼         ▼         │
                                          │      OpenAI API  Tavily API  │
                                          └──────────────────────────────┘
```

### データフロー

1. ユーザーが Streamlit でメッセージを送信
2. Streamlit → FastAPI `POST /chat/{session_id}` を呼ぶ
3. FastAPI がセッションを取得し、Agent に渡す
4. Agent が必要に応じて Tavily 検索ツールを呼び出す
5. OpenAI で回答生成 → FastAPI → Streamlit に返却

---

## ディレクトリ構成

```
superpowers-test/
├── api/
│   ├── main.py          # FastAPI エントリーポイント
│   ├── agent.py         # Agent・Tool の初期化
│   └── session_store.py # セッション管理
├── frontend/
│   └── app.py           # Streamlit UI
├── .env                 # API キー（git 管理外）
└── requirements.txt
```

---

## API 設計

### エンドポイント一覧

| メソッド | パス | 説明 |
|---------|------|------|
| `POST` | `/sessions` | 新規セッション作成、`session_id` を返す |
| `POST` | `/chat/{session_id}` | メッセージ送信、エージェントの返答を返す |
| `GET` | `/chat/{session_id}/history` | 会話履歴を取得 |
| `DELETE` | `/sessions/{session_id}` | セッション削除 |

### リクエスト/レスポンス

```python
# POST /chat/{session_id}
# Request
{ "message": "最新のAIニュースを教えて" }

# Response
{ "reply": "...", "session_id": "abc-123", "used_tools": ["tavily_search"] }
```

### セッション管理

- オンメモリの辞書で管理: `dict[session_id, AgentSession]`
- Agent Framework の `Session` オブジェクトをそのまま保持
- `session_id` は UUID で生成
- ローカル学習用のため DB 永続化はなし

---

## Agent & Tool 設計

### Agent 設定

```python
agent = client.as_agent(
    name="ResearchAgent",
    instructions="""あなたは情報収集の専門家です。
    ユーザーの質問に答えるため、必要に応じて Web 検索を行ってください。
    回答は日本語で、簡潔かつ正確に述べてください。""",
    tools=[tavily_search_tool],
)
```

### Tavily ツール

Agent Framework の `@tool` デコレータで定義し、`tavily-python` ライブラリで検索を実行する。検索結果（タイトル・URL・スニペット）を文字列に整形して Agent に返す。

```python
@tool
async def tavily_search(query: str) -> str:
    """Web を検索して最新情報を取得する"""
    results = tavily_client.search(query, max_results=3)
    # 結果を文字列に整形して返す
```

### 環境変数（`.env`）

```
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4o-mini
TAVILY_API_KEY=...
```

---

## 依存ライブラリ

```
agent-framework --pre
openai
tavily-python
fastapi
uvicorn
streamlit
httpx
python-dotenv
```

---

## フロントエンド設計（Streamlit）

### 画面構成

```
┌─────────────────────────────────────┐
│   AI Research Agent                 │
├─────────────────────────────────────┤
│  [新しい会話を開始]  Session: abc-123 │
├─────────────────────────────────────┤
│                                     │
│  👤 最新のAIニュースを教えて          │
│                                     │
│  🤖 2026年3月現在、注目のAIニュース   │
│     は...                           │
│     🔗 参考: example.com            │
│                                     │
│  👤 もう少し詳しく教えて             │
│  ...                                │
│                                     │
├─────────────────────────────────────┤
│  [メッセージを入力...]        [送信]  │
└─────────────────────────────────────┘
```

### 主な挙動

- 起動時に自動でセッション作成（`POST /sessions`）
- 「新しい会話を開始」ボタンで新規セッション生成・履歴リセット
- `st.chat_message` でチャット形式表示
- エージェントが Tavily を使った場合「🔍 検索しました」バッジを表示
- 送信後、`st.spinner` で `🤖 考え中...` を表示（回答が返るまで）
- 待機中は送信ボタンを無効化（二重送信防止）
- `httpx` で FastAPI を同期呼び出し

---

## 実装時の注意

- Microsoft Agent Framework は現在パブリックプレビューのため、`@tool` デコレータ等の正確な API は実装前に[公式ドキュメント](https://learn.microsoft.com/en-us/agent-framework/)で最新版を確認すること
- OpenAI クライアントの初期化方法は Azure OpenAI と異なる場合があるため、[providers ドキュメント](https://learn.microsoft.com/en-us/agent-framework/agents/providers/)を参照すること

---

## スコープ外

- セッションの DB 永続化
- 認証・認可
- デプロイ（本番環境）
- Agent Framework の Workflow 機能（将来の拡張候補）
- URL フェッチツール
