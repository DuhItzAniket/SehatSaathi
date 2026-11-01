"""Explicit, bounded Groq demo setup. Imported only by --speech groq."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from backend.app.budget import BudgetLedger
from backend.app.provider_policy import ProviderApproval

EXPIRY = datetime(2026, 11, 4, tzinfo=timezone.utc)
CAPS = {'groq_requests': 50, 'groq_audio_seconds': 1500}


def environment(root: Path, *, now=None) -> dict[str, str]:
    now = now or datetime.now(timezone.utc)
    if now >= EXPIRY:
        raise ValueError('The dated demo permission has expired. Review the provider decision before renewing.')
    key = next((line.partition('=')[2].strip().strip('"').strip("'")
                for line in (root / '.env').read_text(encoding='utf-8-sig').splitlines()
                if line.startswith('GROQ_API_KEY=')), '')
    if not key.startswith('gsk_'):
        raise ValueError('Configure the ignored local Groq key. Never paste it into a chat or log.')
    evidence = root / 'docs/evaluation/GROQ_DEMO_SPEECH.md'
    approval = ProviderApproval(provider='groq', purpose='transcription',
        account_reference='owner-confirmed-free-plan-no-paid-billing',
        evidence_id=sha256(evidence.read_bytes()).hexdigest(),
        reviewed_on=datetime(2026,11,1).date(), expires_on=EXPIRY.date(),
        personal_audio_allowed=True, disclosure_version='groq-demo-auto-hi-kn-v2')
    work = root / 'work'; work.mkdir(exist_ok=True)
    approval_path = work / 'groq-demo-approval.json'
    approval_path.write_text(approval.model_dump_json(indent=2), encoding='utf-8')
    ledger_path = work / 'groq-demo-speech.sqlite'
    ledger = BudgetLedger(ledger_path) if ledger_path.exists() else BudgetLedger.arm(ledger_path, CAPS, EXPIRY)
    if not ledger.available({'groq_requests':1, 'groq_audio_seconds':30}, now):
        raise ValueError('The demo speech budget is unavailable or exhausted. Use typing or explicitly start local English.')
    return {'SEHAT_ENABLE_TRANSCRIPTION':'1', 'SEHAT_SPEECH_ENGINE':'groq',
        'GROQ_API_KEY':key, 'SEHAT_PROVIDER_APPROVAL_FILE':str(approval_path),
        'SEHAT_APPROVAL_EVIDENCE_FILE':str(evidence), 'SEHAT_BUDGET_FILE':str(ledger_path)}
