"""Mutated emergency metadata must not become trusted source evidence."""
import json
from pathlib import Path
import shutil

import pytest
from scripts.validate_emergency_packet import PACKET, ROOT, validate_packet


@pytest.fixture
def packet_root(tmp_path):
    for name in [PACKET, Path('docs/sources/acquired.json')]:
        dest = tmp_path/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, dest)
    return tmp_path


def test_real_packet_is_inactive_and_source_mapped():
    packet = validate_packet()
    assert len(packet.sources) == 3
    assert not packet.automatic_routing_enabled


@pytest.mark.parametrize('mutation', ['activate', 'unmapped', 'digest', 'page', 'duplicate', 'fake_bytes', 'real_person', 'extra'])
def test_packet_rejects_invalid_evidence(packet_root, mutation):
    path = packet_root/PACKET
    data = json.loads(path.read_text(encoding='utf-8'))
    if mutation == 'activate': data['automatic_routing_enabled'] = True
    if mutation == 'unmapped': data['passages'][0]['source_id'] = 'invented'
    if mutation == 'digest': data['sources'][2]['sha256'] = '0'*64
    if mutation == 'page': data['passages'][2]['pdf_page'] = 999
    if mutation == 'duplicate': data['sources'].append(data['sources'][0])
    if mutation == 'fake_bytes': data['sources'][0]['sha256'] = '0'*64
    if mutation == 'real_person': data['uncertainty_cases'][0]['synthetic'] = False
    if mutation == 'extra': data['passages'][0]['unsupported_advice'] = 'extra'
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError):
        validate_packet(packet_root)
