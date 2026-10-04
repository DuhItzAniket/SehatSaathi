"""Extract a registered PDF without losing page boundaries or claiming OCR quality."""
import argparse
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('artifact_id')
args = parser.parse_args()
artifacts = json.loads((ROOT/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']
matches = [a for a in artifacts if a['id'] == args.artifact_id]
if len(matches) != 1:
    raise SystemExit('Select one registered acquired artifact.')
artifact = matches[0]
source = (ROOT/artifact['local_path']).resolve()
if not source.is_relative_to((ROOT/'data/raw').resolve()):
    raise SystemExit('Expected a local raw source path.')
if sha256(source.read_bytes()).hexdigest() != artifact['sha256']:
    raise SystemExit('Source digest changed. Extraction stopped.')
reader = PdfReader(source)
pages = [{'pdf_page': i+1, 'text': page.extract_text()} for i, page in enumerate(reader.pages)]
output = ROOT/'data/raw/extracts'/f"{artifact['sha256']}.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps({'source_sha256': artifact['sha256'], 'pages': pages}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'artifact_id': artifact['id'], 'source_sha256': artifact['sha256'],
                  'extractor': 'pypdf', 'extractor_version': importlib.metadata.version('pypdf'),
                  'extract_path': output.relative_to(ROOT).as_posix(),
                  'extract_sha256': sha256(output.read_bytes()).hexdigest(),
                  'pages': len(pages), 'characters_by_page': [len(p['text']) for p in pages],
                  'empty_text_pages': [p['pdf_page'] for p in pages if not p['text'].strip()],
                  'ocr_performed': False, 'human_review_complete': False}, indent=2))
