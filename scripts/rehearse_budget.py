"""Exercise budget persistence across real local processes, without provider calls."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.budget import BudgetDenied, BudgetLedger

CHARGES = {'groq_requests': 1, 'groq_audio_seconds': 30}


def attempt(args):
    path, attempt_id = args
    try:
        return 'reserved' if BudgetLedger(Path(path)).reserve(attempt_id, CHARGES) else 'replay'
    except BudgetDenied:
        return 'denied'


def child(mode, path, attempt_id):
    result = attempt((path, attempt_id))
    if mode == '--exit-after-reserve':
        # Simulate losing the process before a caller receives an acknowledgement.
        os._exit(23 if result == 'reserved' else 24)
    print(result)


def main():
    work = ROOT / 'work'
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='budget-rehearsal-', dir=work) as directory:
        owned = Path(directory).resolve()
        assert owned.is_relative_to(work.resolve())
        path = owned / 'aggregate.sqlite'
        expiry = datetime.now(timezone.utc) + timedelta(minutes=10)
        BudgetLedger.arm(path, {'groq_requests': 6, 'groq_audio_seconds': 180}, expiry)
        first_id = str(uuid4())
        command = [sys.executable, str(Path(__file__).resolve())]
        exited = subprocess.run(command + ['--exit-after-reserve', str(path), first_id],
                                timeout=10, capture_output=True)
        assert exited.returncode == 23, 'Crash reservation did not commit'
        replay = subprocess.run(command + ['--attempt', str(path), first_id], timeout=10,
                                capture_output=True, text=True, check=True)
        assert replay.stdout.strip() == 'replay', 'Restart repeated the reservation'
        with ProcessPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(attempt, [(str(path), str(uuid4())) for _ in range(20)]))
        assert outcomes.count('reserved') == 5 and outcomes.count('denied') == 15, outcomes
        with closing(sqlite3.connect(path)) as db:
            totals = {unit: {'cap': cap, 'used': used} for unit, cap, used in db.execute('SELECT unit, cap, used FROM limits')}
            count = db.execute('SELECT COUNT(*) FROM reservations').fetchone()[0]
        assert totals == {'groq_requests': {'cap': 6, 'used': 6}, 'groq_audio_seconds': {'cap': 180, 'used': 180}}
        assert count == 6
        restarted = subprocess.run(command + ['--attempt', str(path), str(uuid4())], timeout=10,
                                   capture_output=True, text=True, check=True)
        assert restarted.stdout.strip() == 'denied', 'Fresh process bypassed the cap'
        missing = owned / 'missing.sqlite'
        assert attempt((str(missing), str(uuid4()))) == 'denied' and not missing.exists()
        try:
            BudgetLedger.arm(path, {'groq_requests': 100}, expiry)
        except FileExistsError:
            pass
        else:
            raise AssertionError('Re-arming replaced the ledger')
        report = {'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
                  'processes': 8, 'concurrent_attempts': 20, 'reservations_after_crash': 5,
                  'denied_concurrent_attempts': 15, 'committed_reservations': count,
                  'aggregate_units': totals, 'restart_retry_deduplicated': True,
                  'restart_at_cap_denied': True, 'missing_ledger_denied': True,
                  'existing_ledger_rearm_denied': True, 'provider_calls': 0,
                  'scope': 'Local Windows SQLite/process rehearsal; not cloud-host or power-loss evidence'}
        (work / 'budget-rehearsal.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] in {'--exit-after-reserve', '--attempt'}:
        child(*sys.argv[1:])
    else:
        main()
