"""Check scheme provenance against acquisition and permission ledgers, offline."""
from datetime import date
from hashlib import sha256
import json
from backend.app.scheme_screening import ROOT, REVIEW_PATH, load_scheme


def validate(root=ROOT):
    review=json.loads((root/REVIEW_PATH).read_text(encoding='utf-8'))
    # Structural CI can run after expiry; the runtime independently disables stale reviews.
    packet=load_scheme(root,date.fromisoformat(review['approved_on']))
    if packet is None:
        raise ValueError('invalid scheme admission')
    artifacts={a['id']:a for a in json.loads((root/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']}
    policies=json.loads((root/'docs/sources/permissions.json').read_text(encoding='utf-8'))['policies']
    matches=[p for p in policies if p['url']==packet.permission_url and p['sha256']==packet.permission_snapshot_sha256]
    if len(matches)!=1:
        raise ValueError('permission evidence mismatch')
    policy=matches[0]
    paths=[(policy['local_snapshot'],policy['sha256'])]
    for source in packet.sources:
        artifact=artifacts[source.id]
        if (source.sha256,source.url,source.retrieved_on)!=(artifact['sha256'],artifact['source_url'],artifact['retrieved_at'][:10]):
            raise ValueError('source evidence mismatch')
        permitted=[a for a in policy['selected_artifacts'] if a['id']==source.id and a['sha256']==source.sha256
            and a['text_reuse_decision']=='permitted_with_attribution']
        if len(permitted)!=1:
            raise ValueError('selected source lacks permission review')
        paths.append((artifact['local_path'],artifact['sha256']))
    for path,digest in paths:
        local=(root/path).resolve()
        if not local.is_relative_to((root/'data/raw').resolve()):
            raise ValueError('source path outside raw directory')
        if local.exists() and sha256(local.read_bytes()).hexdigest()!=digest:
            raise ValueError('local source bytes changed')
    return packet


if __name__=='__main__':
    validate()
    print('Scheme AST, AI review, source and permission bindings verified. Local benefit approval is not established.')
