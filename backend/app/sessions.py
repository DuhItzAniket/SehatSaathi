"""Bounded, process-local sessions. Ownership requires a separate secret token."""
import hashlib
import secrets
import time
from collections import deque
from dataclasses import dataclass, field
from threading import RLock
from typing import Callable
from backend.app.beneficiary import BeneficiaryContext


class SessionError(Exception):
    def __init__(self, code: str, status: int = 401):
        self.code, self.status = code, status


@dataclass
class Session:
    id: str
    token_hash: bytes
    language: str
    touched_at: float
    turns: dict = field(default_factory=dict)
    transcriptions: dict = field(default_factory=dict)
    requests: deque = field(default_factory=deque)
    beneficiary: BeneficiaryContext = field(default_factory=BeneficiaryContext)


class SessionStore:
    def __init__(self, clock: Callable[[], float] = time.monotonic, ttl: int = 1800, capacity: int = 1000):
        self.clock, self.ttl, self.capacity = clock, ttl, capacity
        self._sessions: dict[str, Session] = {}
        self._creations: deque = deque()
        self.lock = RLock()

    def purge(self) -> None:
        with self.lock:
            now = self.clock()
            for key, value in list(self._sessions.items()):
                if now - value.touched_at >= self.ttl:
                    del self._sessions[key]

    def create(self, language: str) -> tuple[Session, str]:
        with self.lock:
            self.purge()
            now = self.clock()
            while self._creations and now - self._creations[0] >= 60:
                self._creations.popleft()
            if len(self._sessions) >= self.capacity or len(self._creations) >= 120:
                raise SessionError('rate_limited', 429)
            token = secrets.token_urlsafe(32)
            session = Session(secrets.token_urlsafe(24), hashlib.sha256(token.encode()).digest(), language, now)
            self._sessions[session.id] = session
            self._creations.append(now)
            return session, token

    def get(self, session_id: str, token: str | None, touch: bool = True) -> Session:
        with self.lock:
            self.purge()
            value = self._sessions.get(session_id)
            digest = hashlib.sha256((token or '').encode()).digest()
            if value is None or not secrets.compare_digest(value.token_hash, digest):
                raise SessionError('session_unavailable')
            if touch:
                value.touched_at = self.clock()
            return value

    def delete(self, session_id: str, token: str | None) -> None:
        with self.lock:
            value = self.get(session_id, token, touch=False)
            del self._sessions[value.id]

    def change_person(self, session_id: str, token: str | None, expected_revision: int) -> BeneficiaryContext:
        with self.lock:
            session = self.get(session_id, token)
            session.beneficiary.check_revision(expected_revision)
            session.beneficiary.change_person()
            session.turns.clear()
            session.transcriptions.clear()
            return session.beneficiary

    def rate_limit(self, session: Session) -> None:
        now = self.clock()
        while session.requests and now - session.requests[0] >= 60:
            session.requests.popleft()
        if len(session.requests) >= 10:
            raise SessionError('rate_limited', 429)
        session.requests.append(now)
