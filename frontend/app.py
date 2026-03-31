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
        try:
            st.session_state.session_id = create_session()
            st.session_state.messages = []
            st.rerun()
        except Exception as e:
            st.error(f"セッションの作成に失敗しました: {e}")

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
