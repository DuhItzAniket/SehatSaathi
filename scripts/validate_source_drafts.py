"""Check inactive drafts and honest AI review provenance; never admit content."""
from hashlib import sha256
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def validate_draft(path: Path, artifacts: dict, root: Path = ROOT) -> None:
    draft = json.loads(path.read_text(encoding='utf-8'))
    reviewed = draft['schema_version'] == 2
    if reviewed:
        assert draft['status'] == 'source_reviewed'
        assert draft['review']['reviewer_type'] == 'ai'
        assert draft['review']['independent'] is False and draft['review']['qualified_clinical_review'] is False
    else:
        assert draft['schema_version'] == 1 and draft['status'] == 'draft' and draft['review'] is None
    assert draft['admitted'] is False
    assert draft['enabled_capabilities'] and all(value is False for value in draft['enabled_capabilities'].values())
    for id, digest in draft['source_versions'].items():
        assert artifacts[id]['sha256'] == digest, 'Source version mismatch'
    entries = list(draft['fields'].values()) + draft['observed_payment_rows']
    for field in entries:
        assert field['review_state'] in ('source_supported', 'unresolved', 'source_supported_as_observation') if reviewed else field['review_state'] == 'draft'
        if 'value' in field and field['value'] is None:
            assert field['unresolved_reason'], 'Unknown field needs its actual missing evidence'
            if reviewed:
                assert field['review_state'] == 'unresolved'
        else:
            assert field['evidence'], 'Proposed value has no source mapping'
            if reviewed and 'value' in field:
                assert field['review_state'] == 'source_supported'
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
        if reviewed:
            assert row['review_state'] == 'source_supported_as_observation' and row['scope_note']
            if row['recipient'] == 'asha':
                parts = row['components']
                assert len(parts) == 2 and {p['purpose'] for p in parts} == {'antenatal_care', 'facilitating_institutional_delivery'}
                assert all(type(p['amount']) is int and p['amount'] >= 0 and p['currency'] == 'INR' for p in parts)
                assert sum(p['amount'] for p in parts) == row['amount'], 'Component total changed'
            else:
                assert row['components'] == []
    if reviewed:
        reviews = [json.loads(p.read_text(encoding='utf-8')) for p in (root/'docs/sources/reviews').glob('*.json')]
        matches = [r for r in reviews if r['id'] == draft['review']['id']]
        assert len(matches) == 1, 'Missing or duplicate review'
        review = matches[0]
        assert review['method'] == 'ai_source_review' and review['reviewer']['type'] == 'ai'
        assert review['reviewer']['name'] == draft['review']['reviewer_name']
        assert review['reviewer']['independent'] is False and review['reviewer']['qualified_clinical_review'] is False
        assert review['reviewer']['human_reviewer'] is None and review['admission_authorized'] is False
        assert review['reviewed_on'] == draft['review']['reviewed_on']
        assert review['reviewed_draft'] == path.relative_to(root).as_posix()
        assert review['reviewed_draft_sha256'] == sha256(path.read_bytes()).hexdigest(), 'Reviewed draft changed'
        original = (root/review['original_draft']).resolve()
        assert original.is_relative_to((root/'docs/sources/drafts').resolve())
        assert review['original_draft_sha256'] == sha256(original.read_bytes()).hexdigest(), 'Original draft changed'
        assert review['source_versions'] == draft['source_versions']
        assert set(review['field_decisions']) == set(draft['fields']), 'Incomplete field review'
        for name, field in draft['fields'].items():
            assert review['field_decisions'][name]['decision'] == field['review_state']
            assert review['field_decisions'][name]['reason']
        ids = [r['id'] for r in draft['observed_payment_rows']]
        assert len(ids) == len(set(ids)) and set(review['payment_decisions']) == set(ids)
        assert all(review['payment_decisions'][id]['decision'] == 'source_supported_as_observation' and review['payment_decisions'][id]['reason'] for id in ids)


def main():
    artifacts = {a['id']: a for a in json.loads((ROOT/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']}
    paths = sorted((ROOT/'docs/sources/drafts').glob('*.json'))
    for path in paths:
        validate_draft(path, artifacts)
    print(f'Checked source mapping and review provenance for {len(paths)} inactive draft(s). No content was admitted or enabled.')


if __name__ == '__main__':
    main()
