"""Audit offline collection metadata; prints aggregate counts, never utterances."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.intent_data import IntentSample, audit_samples

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('jsonl', type=Path)
parser.add_argument('--evidence', type=Path, help='Controlled consent/review ID register, kept outside Git')
args = parser.parse_args()
try:
    if args.jsonl.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('oversized_collection')
    lines = args.jsonl.read_text(encoding='utf-8').splitlines()
    if len(lines) > 10000:
        raise ValueError('oversized_collection')
    samples = [IntentSample.model_validate_json(line) for line in lines if line.strip()]
    evidence = json.loads(args.evidence.read_text(encoding='utf-8')) if args.evidence else {}
    report = audit_samples(samples, trusted_consent=evidence.get('consent_evidence_ids', ()),
                           trusted_reviews=evidence.get('review_evidence_ids', ()),
                           reviewers=evidence.get('reviewer_ids', ()))
except (ValueError, OSError, KeyError, TypeError):
    raise SystemExit('Collection cannot be read or has invalid rows. Check the schema locally; no submitted text is included in this error.') from None
print(json.dumps(report, indent=2))
raise SystemExit(1 if report['problems'] else 0)
