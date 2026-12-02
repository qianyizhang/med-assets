"""Verify the exact payloads in the retained Achilles review receipt."""
import argparse
import json
from pathlib import Path

from med_assets.derivatives import verified_review_source

ROOT = Path(__file__).resolve().parents[3]
RECEIPT = 'reviews/draft_muscle/2026-10-23-achilles-context/record.json'


def verify(repo: Path) -> int:
    receipt = json.loads((repo / RECEIPT).read_text())
    if receipt['newAcceptedCandidateCount'] != 0 or receipt['originalGatesChanged']:
        raise ValueError('Unexpected Achilles review scope.')
    for entry in receipt['files']:
        verified_review_source(repo, {**entry, 'path': entry['file']})
    return len(receipt['files'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=ROOT)
    args = parser.parse_args()
    print(f'{verify(args.repo)} exact payloads verified. The evidence is a limited static supplement.')
