"""Check source mapping in inactive review drafts; this never approves content."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
artifacts = {a['id']: a for a in json.loads((ROOT/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']}
count = 0
for path in sorted((ROOT/'docs/sources/drafts').glob('*.json')):
    draft = json.loads(path.read_text(encoding='utf-8'))
    assert draft['schema_version'] == 1 and draft['status'] == 'draft'
    assert draft['admitted'] is False and draft['review'] is None
    assert draft['enabled_capabilities'] and all(value is False for value in draft['enabled_capabilities'].values())
    for id, digest in draft['source_versions'].items():
        assert artifacts[id]['sha256'] == digest, 'Source version mismatch'
    entries = list(draft['fields'].values()) + draft['observed_payment_rows']
    for field in entries:
        assert field['review_state'] == 'draft'
        if 'value' in field and field['value'] is None:
            assert field['unresolved_reason'], 'Unknown field needs its actual missing evidence'
        else:
            assert field['evidence'], 'Proposed value has no source mapping'
        for ref in field['evidence']:
            assert ref['source_id'] in draft['source_versions'] and ref['section']
            source = artifacts[ref['source_id']]
            if source['content_type'] == 'application/pdf':
                assert type(ref['pdf_page']) is int and 1 <= ref['pdf_page'] <= source['pages']
            else:
                assert ref['pdf_page'] is None
    for row in draft['observed_payment_rows']:
        assert type(row['amount']) is int and row['amount'] >= 0
        assert row['recipient'] in ('mother', 'asha') and row['currency'] == 'INR'
        assert row['state_category'] in ('LPS', 'HPS') and row['area'] in ('rural', 'urban')
        assert row['basis'] == 'per_delivery'
    count += 1
print(f'Checked source mapping for {count} inactive draft(s). No content was approved or enabled.')
