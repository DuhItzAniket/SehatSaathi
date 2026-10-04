"""Operator commands use temporary synthetic ledgers, never a live account."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def run(*args):
    return subprocess.run([sys.executable, 'scripts/operate.py', *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True)


def test_operator_budget_cannot_be_replaced_and_disarm_keeps_accounting(tmp_path):
    ledger = tmp_path/'synthetic.sqlite'
    expiry = (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
    assert run('arm-speech-budget', '--file', ledger, '--requests', 0, '--expires', expiry).returncode == 1
    assert not ledger.exists()
    args = ('arm-speech-budget', '--file', ledger, '--requests', 2, '--expires', expiry)
    assert run(*args).returncode == 0
    assert run(*args).returncode == 1
    status = json.loads(run('budget-status', '--file', ledger).stdout)
    assert status['armed'] and status['units']['groq_audio_seconds']['cap'] == 60
    assert run('disarm-budget', '--file', ledger).returncode == 0
    assert not json.loads(run('budget-status', '--file', ledger).stdout)['armed']
    missing = tmp_path/'missing.sqlite'
    assert run('budget-status', '--file', missing).returncode == 1
    assert not missing.exists()


def test_operator_audit_does_not_admit_empty_corpus(tmp_path):
    manifest = tmp_path/'empty.json'
    manifest.write_text(json.dumps({'records': [], 'reviewers': {}, 'evidence_ids': []}))
    result = run('audit-content', '--manifest', manifest)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {'records': 0, 'admitted': 0, 'rejected': {}}
