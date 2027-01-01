"""Ephemeral capability sessions for synthetic demo participants only."""

import hashlib
import secrets
import threading
import time

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)
_sessions = {}
_lock = threading.Lock()
TTL_SECONDS = 3600
MAX_SESSIONS = 1000


def issue_demo_token(actor_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with _lock:
        now = time.monotonic()
        for key, (_, expiry) in list(_sessions.items()):
            if expiry <= now:
                del _sessions[key]
        if len(_sessions) >= MAX_SESSIONS:
            raise HTTPException(429, "Demo session capacity reached")
        _sessions[hashlib.sha256(token.encode()).digest()] = (actor_id, now + TTL_SECONDS)
    return token


def current_actor(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> int:
    if credentials is None or len(credentials.credentials) > 512:
        raise HTTPException(401, "A demo session token is required")
    with _lock:
        session = _sessions.get(hashlib.sha256(credentials.credentials.encode()).digest())
        if session is None or session[1] <= time.monotonic():
            raise HTTPException(401, "Demo session expired or invalid")
        return session[0]


def require_actor(expected_id: int, actor_id: int) -> None:
    if expected_id != actor_id:
        raise HTTPException(403, "This demo session does not own that record")
