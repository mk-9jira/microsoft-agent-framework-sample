# AI Research Agent

Microsoft Agent Framework (Python) を用いた AI リサーチエージェントの学習・動作検証プロジェクト。Tavily による Web 検索機能を持つマルチターン会話エージェントを、FastAPI バックエンドと Streamlit フロントエンドで構成する。

---

## 概要

このプロジェクトは Microsoft Agent Framework の主要コンセプト（Agent・Thread・Tool・FunctionMiddleware）を実践的に学ぶことを目的としている。ローカル環境で FastAPI サーバーと Streamlit UI を起動し、ブラウザからエージェントとマルチターン会話できる。

**主な機能:**

- Web 検索（Tavily API）を使った最新情報の取得
- スレッドベースのマルチターン会話セッション管理
- 検索ツールが使われた際の UI 上へのバッジ表示
- REST API によるセッション管理（作成・会話・削除）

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
                                          │  │  │   ResearchAgent   │   │ │
                                          │  │  │  + AgentThread    │   │ │
                                          │  │  │  + tavily_search  │   │ │
                                          │  │  └──────────────────┘   │ │
                                          │  └─────────────────────────┘ │
                                          │                               │
                                          │       OpenAI API  Tavily API  │
                                          └──────────────────────────────┘
```

---

## 必要条件

- Python 3.11 以上
- [uv](https://docs.astral.sh/uv/) パッケージマネージャー
- OpenAI API キー
- Tavily API キー（[無料プランあり](https://tavily.com/)）

---

## セットアップ

### 1. 仮想環境の作成と依存ライブラリのインストール

```bash
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env.example` をコピーして `.env` を作成し、各 API キーを設定する。

```bash
cp .env.example .env
```

```ini
# .env
OPENAI_API_KEY=your-openai-api-key
OPENAI_CHAT_MODEL_ID=gpt-4o-mini
TAVILY_API_KEY=your-tavily-api-key
```

> [!NOTE]
> `.env` はリポジトリに含まれない。API キーを誤ってコミットしないよう注意すること。

---

## 起動方法

FastAPI サーバーと Streamlit フロントエンドを別々のターミナルで起動する。

**FastAPI サーバー（ポート 8000）:**

```bash
uvicorn api.main:app --reload
```

**Streamlit フロントエンド（ポート 8501）:**

```bash
streamlit run frontend/app.py
```

ブラウザで `http://localhost:8501` にアクセスすると UI が表示される。

> [!TIP]
> FastAPI の対話的 API ドキュメントは `http://localhost:8000/docs` で確認できる。

---

## API リファレンス

| メソッド | パス | 説明 |
|---------|------|------|
| `POST` | `/sessions` | 新規セッション作成。`session_id` を返す |
| `POST` | `/chat/{session_id}` | メッセージ送信。エージェントの返答を返す |
| `GET` | `/chat/{session_id}/history` | 会話履歴を取得 |
| `DELETE` | `/sessions/{session_id}` | セッション削除 |

### リクエスト / レスポンス例

```bash
# セッション作成
curl -X POST http://localhost:8000/sessions
# {"session_id": "abc-123-..."}

# メッセージ送信
curl -X POST http://localhost:8000/chat/abc-123 \
  -H "Content-Type: application/json" \
  -d '{"message": "最新のAIニュースを教えて"}'
# {"reply": "...", "session_id": "abc-123", "used_tools": ["tavily_search"]}
```

---

## テスト

```bash
pytest tests/ -v
```

21 件のテストが含まれる（セッション管理・エージェント・API エンドポイント）。

---

## ディレクトリ構成

```
├── api/
│   ├── agent.py         # Agent・Tool・ToolTrackingMiddleware の定義
│   ├── main.py          # FastAPI エントリーポイント
│   └── session_store.py # オンメモリ セッション管理
├── frontend/
│   └── app.py           # Streamlit UI
├── tests/
│   ├── test_agent.py
│   ├── test_api.py
│   └── test_session_store.py
├── .env.example
└── requirements.txt
```

---

## 技術スタック

| カテゴリ | ライブラリ |
|---------|-----------|
| Agent Framework | `agent-framework` (Microsoft, パブリックプレビュー) |
| LLM | OpenAI Chat Completions API (`gpt-4o-mini`) |
| Web 検索 | Tavily (`tavily-python`) |
| バックエンド | FastAPI + Uvicorn |
| フロントエンド | Streamlit |
| HTTP クライアント | httpx |
| テスト | pytest + pytest-asyncio |

> [!IMPORTANT]
> Microsoft Agent Framework は現在パブリックプレビュー段階であり、API が変更される可能性がある。最新情報は[公式ドキュメント](https://learn.microsoft.com/en-us/agent-framework/)を参照すること。
