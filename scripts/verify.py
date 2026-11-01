"""Run the same local checks as CI, stopping at the first failed command."""
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
npm=shutil.which('npm.cmd') or shutil.which('npm')
if not npm:raise SystemExit('npm is required')
steps=[
 [sys.executable,'scripts/check_source_boundaries.py'],
 [sys.executable,'scripts/validate_locale_drafts.py'],
 [sys.executable,'scripts/validate_locale_review.py'],
 [sys.executable,'scripts/validate_region_boundary.py'],
 [sys.executable,'scripts/validate_source_drafts.py'],
 [sys.executable,'scripts/validate_health_cards.py'],
 [sys.executable,'scripts/validate_emergency_packet.py'],
 [sys.executable,'-m','scripts.validate_emergency_review'],
 [sys.executable,'-m','scripts.emergency_policy_harness'],
 [sys.executable,'-m','scripts.validate_scheme_admission'],
 [sys.executable,'-m','scripts.validate_content_translations'],
 [sys.executable,'scripts/export_openapi.py','--check'],
 [sys.executable,'-m','pytest','backend/tests'],
 [npm,'--prefix','frontend','run','api:types'],
 ['git','diff','--exit-code','--','docs/openapi.json','frontend/src/generated/api.d.ts'],
 [npm,'--prefix','frontend','run','typecheck'],
 [npm,'--prefix','frontend','run','test'],
 [npm,'--prefix','frontend','run','build'],
 [sys.executable,'scripts/audit_release.py'],
]
for command in steps:
    result=subprocess.run(command,cwd=ROOT)
    if result.returncode:raise SystemExit(result.returncode)
print('All local verification steps passed.')
