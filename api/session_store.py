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
