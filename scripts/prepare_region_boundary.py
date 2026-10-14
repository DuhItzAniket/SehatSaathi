"""Reproduce the approved subset from a separately downloaded public source file."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from validate_region_boundary import PACKET, RECORD, ROOT, validate

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
args = parser.parse_args()
record = json.loads((ROOT/RECORD).read_text(encoding='utf-8'))
source = args.source.read_bytes()
if sha256(source).hexdigest() != record['source_sha256']:
    raise SystemExit('Source bytes differ from the reviewed version; no output was written.')
features = json.loads(source)['features']
matches = [feature for feature in features if feature['properties'].get('shapeISO') == 'IN-KA']
if len(matches) != 1 or matches[0]['properties'] != record['feature_properties']:
    raise SystemExit('Source feature differs from the reviewed selection; no output was written.')
packet = {'regionId': 'IN-KA', 'geometry': matches[0]['geometry']}
validate(packet, record)
(ROOT/PACKET).write_text(json.dumps(packet, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf-8', newline='\n')
print('Reproduced the reviewed Karnataka subset without coordinate changes.')
