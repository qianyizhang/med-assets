"""Check the exact payloads in the bounded marrow comparison receipt."""
import json
from pathlib import Path

from med_assets.derivatives import verified_review_source

ROOT = Path(__file__).resolve().parents[3]
receipt = json.loads((ROOT / 'reviews/draft_bone/2026-10-23-marrow-comparison/bounded-record.json').read_text())
if receipt['newAcceptedCandidateCount'] != 0 or receipt['originalGatesChanged']:
    raise ValueError('Unexpected marrow comparison scope.')
for entry in receipt['files']:
    verified_review_source(ROOT, {**entry, 'path': entry['file']})
print('Exact inputs for the bounded static marrow comparison verified.')
