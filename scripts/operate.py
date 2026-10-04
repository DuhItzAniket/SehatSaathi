"""Local operator actions. Never sends a provider request or prints secrets."""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.budget import BudgetDenied, BudgetLedger
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord
from backend.app.speech_runtime import SpeechRuntime
from backend.app.media import decoder_available


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('preflight', help='Check local speech prerequisites without sending audio')
    admission = commands.add_parser('audit-content', help='Check manifest admission metadata')
    admission.add_argument('--manifest', type=Path, default=ROOT/'data/knowledge/manifest.json')
    arm = commands.add_parser('arm-speech-budget', help='Explicitly create a new bounded ledger')
    arm.add_argument('--file', type=Path, required=True)
    arm.add_argument('--requests', type=int, required=True)
    arm.add_argument('--expires', required=True, help='Future ISO timestamp with timezone')
    for name in ('budget-status', 'disarm-budget'):
        command = commands.add_parser(name)
        command.add_argument('--file', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'preflight':
            print(json.dumps({'decoder_available': decoder_available(),
                              'transcription_available': SpeechRuntime.from_environment().available(),
                              'provider_request_sent': False}))
        elif args.command == 'audit-content':
            manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
            records = [KnowledgeRecord.model_validate_json(json.dumps(r)) for r in manifest['records']]
            policy = AdmissionPolicy(reviewers=manifest['reviewers'], evidence_ids=manifest['evidence_ids'])
            accepted = policy.admit(records, date.today())
            print(json.dumps({'records': len(records), 'admitted': len(accepted),
                              'rejected': {r.id: policy.rejection_reasons(r, date.today())
                                           for r in records if r not in accepted}}))
            return int(len(accepted) != len(records))
        elif args.command == 'arm-speech-budget':
            expiry = datetime.fromisoformat(args.expires)
            if args.requests <= 0 or expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                raise ValueError('Invalid cap or expiry')
            BudgetLedger.arm(args.file, {'groq_requests': args.requests,
                                        'groq_audio_seconds': args.requests * 30}, expiry)
            print('New speech budget armed. This does not enable a provider.')
        elif args.command == 'disarm-budget':
            BudgetLedger(args.file).disarm()
            print('Budget disarmed. Existing reservations were preserved.')
        elif args.command == 'budget-status':
            with BudgetLedger(args.file).connection() as db:
                version, armed, expires = db.execute('SELECT version,armed,expires_at FROM control').fetchone()
                units = {unit: {'cap': cap, 'reserved': used}
                         for unit, cap, used in db.execute('SELECT unit,cap,used FROM limits')}
            print(json.dumps({'version': version, 'armed': armed == 1, 'expires_at': expires, 'units': units}))
    except (OSError, ValueError, KeyError, TypeError, BudgetDenied):
        # Do not print malformed evidence, raw configuration, paths or credentials.
        print('Operation failed. Check the file, schema, permissions, cap and expiry; existing budgets cannot be replaced.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
