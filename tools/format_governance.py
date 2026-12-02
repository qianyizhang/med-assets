#!/usr/bin/env python3
"""Check or format the repository's three authored governance ledgers."""

import argparse
import json
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys
from med_assets.delivery_catalog import DELIVERY_INDEX
from med_assets.governance import encode_ledger, write_atomic
from med_assets.teaching import ASSESSMENTS, check_promotion_journal, locked_store

from assetkit.gallery import ADMISSION

ROOT = Path(__file__).resolve().parents[1]
LEDGERS = {DELIVERY_INDEX: "assets", ASSESSMENTS: "assessments", ADMISSION: "paths"}


def format_ledgers(repo: Path, *, write: bool = False) -> None:
    with locked_store(repo, exclusive=write):
        check_promotion_journal(repo)
        updates = []
        for name, entries_key in LEDGERS.items():
            path = repo_file(repo, name)
            raw = path.read_bytes()
            try:
                document = json.loads(raw, object_pairs_hook=unique_keys)
                if not isinstance(document, dict):
                    raise ValueError("Expected a ledger object")
                canonical = encode_ledger(document, entries_key)
            except ValueError as error:
                raise ValueError(f"Invalid governance ledger {name} ({error})") from error
            if raw != canonical.encode():
                if not write:
                    raise ValueError(f"Non-canonical governance ledger {name}. "
                                     "Run uv run python tools/format_governance.py --write.")
                updates.append((path, raw, canonical))
        for path, raw, canonical in updates:
            if path.read_bytes() != raw:
                raise ValueError(f"Governance ledger changed during formatting: {path.relative_to(repo)}")
            write_atomic(path, canonical)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Rewrite the ledgers in canonical format")
    args = parser.parse_args()
    try:
        format_ledgers(ROOT, write=args.write)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("Verified canonical format for the three governance ledgers.")


if __name__ == "__main__":
    main()
