import json
from pathlib import Path

import pytest

from scripts.validate_region_boundary import digest, validate

ROOT = Path(__file__).resolve().parents[2]


def records():
    return (json.loads((ROOT/'data/regions/karnataka-boundary.json').read_text(encoding='utf-8')),
            json.loads((ROOT/'data/regions/provenance.json').read_text(encoding='utf-8')))


def test_reviewed_subset_and_limits():
    packet, record = records()
    validate(packet, record)
    assert sum(len(ring) for ring in packet['geometry']['coordinates']) == 4917


@pytest.mark.parametrize('key,value', [('download_url', 'https://example.org/unreviewed'),
    ('original_license_url', ''), ('source_sha256', '0'*64), ('packet', 'other.json'),
    ('border_margin_metres', 0), ('maximum_accuracy_metres', 1000000)])
def test_changed_source_or_use_limits_fail(key, value):
    packet, record = records()
    record[key] = value
    with pytest.raises(ValueError):
        validate(packet, record)


def test_silent_coordinate_change_fails_binding():
    packet, record = records()
    packet['geometry']['coordinates'][0][1][0] += .1
    with pytest.raises(ValueError, match='boundary_binding_changed'):
        validate(packet, record)


@pytest.mark.parametrize('kind', ['unclosed', 'not_finite', 'boolean', 'wrong_region', 'out_of_range'])
def test_invalid_geometry_is_rejected_even_after_rebinding(kind):
    packet, record = records()
    if kind == 'unclosed':
        packet['geometry']['coordinates'][0].pop()
    elif kind == 'wrong_region':
        packet['regionId'] = 'IN-UP'
    else:
        packet['geometry']['coordinates'][0][1][0] = {'not_finite': float('nan'), 'boolean': True, 'out_of_range': 181}[kind]
    record['packet_digest'] = digest(packet)
    with pytest.raises(ValueError):
        validate(packet, record)
