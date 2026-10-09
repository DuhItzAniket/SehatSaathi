"""Check emergency draft provenance; never certify clinical or language accuracy."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
PACKET = Path('docs/sources/emergency/packet-v1.json')


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Source(Strict):
    id: str
    url: str
    title: str
    publisher: str
    checked_on: str
    method: Literal['web_reader', 'downloaded_pdf']
    sha256: str | None
    artifact_id: str | None
    pages: int | None
    limits: str = Field(min_length=1)


class Passage(Strict):
    id: str
    source_id: str
    pdf_page: int | None
    section: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    limits: str = Field(min_length=1)


class UncertaintyCase(Strict):
    id: str
    locale: Literal['en', 'hi-en']
    input: str = Field(min_length=1)
    review_question: str = Field(min_length=1)
    synthetic: Literal[True]


class Packet(Strict):
    id: Literal['emergency-source-packet-v1']
    version: Literal[1]
    status: Literal['inactive_draft']
    automatic_routing_enabled: Literal[False]
    sources: list[Source] = Field(min_length=1)
    passages: list[Passage] = Field(min_length=1)
    uncertainty_cases: list[UncertaintyCase] = Field(min_length=1)
    unresolved: list[str] = Field(min_length=1)


def validate_packet(root=ROOT):
    packet = Packet.model_validate_json((root/PACKET).read_bytes())
    artifacts = json.loads((root/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']
    for group in (packet.sources, packet.passages, packet.uncertainty_cases):
        if len({item.id for item in group}) != len(group):
            raise ValueError('duplicate IDs')
    sources = {s.id: s for s in packet.sources}
    for source in sources.values():
        url = urlsplit(source.url)
        if url.scheme != 'https' or not url.hostname or url.username or url.password:
            raise ValueError('invalid source URL')
        date.fromisoformat(source.checked_on)
        if source.method == 'web_reader':
            if any(v is not None for v in (source.sha256, source.artifact_id, source.pages)):
                raise ValueError('web observation must not claim downloaded bytes')
        else:
            matches = [a for a in artifacts if a['id'] == source.artifact_id]
            if len(matches) != 1:
                raise ValueError('missing acquired artifact')
            artifact = matches[0]
            if not source.pages or source.pages < 1 or any((artifact[key] != value) for key, value in
                    [('sha256', source.sha256), ('source_url', source.url), ('pages', source.pages)]):
                raise ValueError('source version mismatch')
            local = (root/artifact['local_path']).resolve()
            if not local.is_relative_to((root/'data/raw').resolve()):
                raise ValueError('raw source path outside expected directory')
            if local.exists() and sha256(local.read_bytes()).hexdigest() != source.sha256:
                raise ValueError('downloaded bytes changed')
    for passage in packet.passages:
        source = sources.get(passage.source_id)
        if not source:
            raise ValueError('unmapped passage')
        if source.method == 'downloaded_pdf':
            if passage.pdf_page is None or not 1 <= passage.pdf_page <= source.pages:
                raise ValueError('invalid PDF page')
        elif passage.pdf_page is not None:
            raise ValueError('web source has no PDF page')
    return packet


if __name__ == '__main__':
    packet = validate_packet()
    print(f'Checked {len(packet.sources)} emergency sources and {len(packet.uncertainty_cases)} synthetic uncertainty cases. Automatic routing remains disabled.')
