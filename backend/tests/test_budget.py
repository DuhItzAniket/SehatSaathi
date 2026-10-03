from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from backend.app.budget import BudgetDenied, BudgetLedger
NOW=datetime(2026,10,4,tzinfo=timezone.utc)


def ledger(tmp_path,cap=5):
    return BudgetLedger.arm(tmp_path/'budget.sqlite',{'groq_requests':cap,'groq_audio_seconds':cap*30},NOW+timedelta(days=1))


def test_concurrent_reservations_cannot_overspend(tmp_path):
    budget=ledger(tmp_path)
    def attempt(_):
        try:return budget.reserve(str(uuid4()),{'groq_requests':1,'groq_audio_seconds':30},NOW)
        except BudgetDenied:return False
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert sum(pool.map(attempt,range(20)))==5
    restarted=BudgetLedger(budget.path)
    with pytest.raises(BudgetDenied):restarted.reserve(str(uuid4()),{'groq_requests':1},NOW)


def test_idempotence_and_atomic_multi_unit_failure(tmp_path):
    budget=ledger(tmp_path,1)
    id=str(uuid4())
    with pytest.raises(BudgetDenied):budget.reserve(id,{'groq_requests':1,'groq_audio_seconds':31},NOW)
    assert budget.reserve(id,{'groq_requests':1,'groq_audio_seconds':30},NOW)
    assert not budget.reserve(id,{'groq_requests':1,'groq_audio_seconds':30},NOW)
    with pytest.raises(BudgetDenied):budget.reserve(id,{'groq_requests':1},NOW)


def test_missing_disarmed_expired_and_existing_files_fail_closed(tmp_path):
    with pytest.raises(BudgetDenied):BudgetLedger(tmp_path/'missing.sqlite').reserve(str(uuid4()),{'groq_requests':1},NOW)
    assert not (tmp_path/'missing.sqlite').exists()
    budget=ledger(tmp_path)
    with pytest.raises(FileExistsError):ledger(tmp_path)
    with pytest.raises(BudgetDenied):budget.reserve(str(uuid4()),{'groq_requests':1},NOW+timedelta(days=2))
    budget.disarm()
    with pytest.raises(BudgetDenied):budget.reserve(str(uuid4()),{'groq_requests':1},NOW)
