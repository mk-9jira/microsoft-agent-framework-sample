# Langfuse Cloud Observability 設計

## 概要

エージェントの Observability を Langfuse Cloud で実現する。LLM 呼び出し（Generation）とツール実行（Span）をリクエスト単位でトレースし、セッション ID でグルーピングする。

## アプローチ

`@observe()` デコレータベース。Langfuse の `@observe()` をエージェント実行関数とツール関数に付与し、ネストしたトレースツリーを構築する。LLM 呼び出しは `wrap_openai()` による OpenAI クライアントラッパーで自動キャプチャする。

## トレース構造

### ツール呼び出しなし（単純な質問応答）

```
Trace (session_id=xxx)
└── Span: chat
    └── Generation #1: ChatCompletion (ユーザー質問 → 直接回答)
```

### ツール呼び出し1回（典型的な検索フロー）

```
Trace (session_id=xxx)
└── Span: chat
    ├── Generation #1: ChatCompletion (ユーザー質問 → tool_call: tavily_search)
    ├── Span: tavily_search (検索実行)
    └── Generation #2: ChatCompletion (ツール結果を含むメッセージ → 最終回答)
```

### ツール呼び出し複数回（追加調査が必要な場合）

エージェントが1回の検索結果では不十分と判断し、追加検索を行うケース。

```
Trace (session_id=xxx)
└── Span: chat
    ├── Generation #1: ChatCompletion (ユーザー質問 → tool_call: tavily_search)
    ├── Span: tavily_search (1回目の検索)
    ├── Generation #2: ChatCompletion (検索結果を評価 → tool_call: tavily_search)
    ├── Span: tavily_search (2回目の検索)
    └── Generation #3: ChatCompletion (全検索結果を統合 → 最終回答)
```

Generation の回数は `ツール呼び出し回数 + 1` となる。各 Generation は OpenAI API への1回のリクエスト/レスポンスに対応する。

- **Trace**: リクエスト単位。Langfuse の `session_id` に FastAPI のセッション ID をマッピング
- **Span**: エージェント実行全体(`chat`)とツール実行(`tavily_search`)
- **Generation**: OpenAI API 呼び出し。入出力メッセージ、トークン使用量、レイテンシ、モデル名が自動記録。`wrap_openai()` により自動キャプチャされるため、回数に関わらず全て記録される

## 変更対象ファイル

### `api/agent.py`

- `tavily_search` に `@observe()` デコレータを付与 → ツール実行がスパンとして記録
- `OpenAIChatClient` に渡す OpenAI クライアントを `wrap_openai()` でラップ → LLM 呼び出しが Generation として自動記録
- `create_agent()` に Langfuse 用のクライアント初期化を追加

### `api/main.py`

- `chat` エンドポイントを `@observe()` で修飾し、トレースのルートスパンを作成
- `langfuse_context.update_current_trace(session_id=session_id)` でセッション ID を紐付け
- アプリ終了時に `langfuse.flush()` を呼び出してバッファを確実に送信

### `.env.example`

- `LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY`、`LANGFUSE_HOST` を追加

### `requirements.txt`

- `langfuse` パッケージを追加

### 変更しないファイル

- `api/session_store.py` — 変更不要
- `frontend/app.py` — 変更不要
- `ToolTrackingMiddleware` — そのまま残す（Langfuse のトレースとは独立して動作）

## エラーハンドリング

- Langfuse SDK はデフォルトでエラーを握りつぶし、アプリケーションの動作に影響を与えない（fire-and-forget 方式で非同期送信）
- `LANGFUSE_*` 環境変数が未設定の場合、トレースを送信しないだけで例外は発生しない
- 追加のエラーハンドリングコードは不要

## テスト

- 既存テストは変更不要。`@observe()` は関数の振る舞いを変えない
- Langfuse のトレース送信自体の単体テストは追加しない。Langfuse ダッシュボードでの実トレース確認で代替
