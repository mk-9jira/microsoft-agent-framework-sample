from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from langfuse import get_client, observe, propagate_attributes
from pydantic import BaseModel

from api.agent import ToolTrackingMiddleware, create_agent
from api.session_store import SessionStore

load_dotenv()

store = SessionStore()
_agent: Any = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _agent
    _agent = create_agent()
    yield
    get_client().flush()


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
@observe()
async def chat(session_id: str, request: ChatRequest):
    with propagate_attributes(session_id=session_id):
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
