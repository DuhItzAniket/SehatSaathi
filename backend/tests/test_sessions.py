import pytest
from backend.app.sessions import SessionError, SessionStore


def test_id_alone_cannot_read_or_delete():
    store = SessionStore()
    a, ta = store.create('en')
    b, tb = store.create('hi-en')
    for token in (None, '', a.id, tb):
        with pytest.raises(SessionError):
            store.get(a.id, token)
        with pytest.raises(SessionError):
            store.delete(a.id, token)
    assert store.get(a.id, ta).language == 'en'
    store.delete(a.id, ta)
    with pytest.raises(SessionError):
        store.get(a.id, ta)


def test_inactivity_expiry_and_bounded_storage():
    now = [0.0]
    store = SessionStore(clock=lambda: now[0], ttl=30, capacity=1)
    a, token = store.create('en')
    with pytest.raises(SessionError):
        store.create('en')
    now[0] = 30
    with pytest.raises(SessionError):
        store.get(a.id, token)
    assert len(store._sessions) == 0
    store.create('en')


def test_rate_limit_recovers_after_window():
    now = [0.0]
    store = SessionStore(clock=lambda: now[0])
    a, _ = store.create('en')
    for _ in range(10):
        store.rate_limit(a)
    with pytest.raises(SessionError) as e:
        store.rate_limit(a)
    assert e.value.status == 429
    now[0] = 60
    store.rate_limit(a)
