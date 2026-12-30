"""Check prepared Bio OS bindings or export a fresh directory for review."""

import argparse
from pathlib import Path

from assetkit.bio_os import handoff
from assetkit.errors import AssetKitError


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--stage", type=Path, help="New directory under an existing parent")
    actions.add_argument("--check", type=Path, help="Bio OS checkout to compare")
    options = parser.parse_args()
    try:
        count = handoff(
            Path(__file__).resolve().parents[1], stage=options.stage, check=options.check
        )
    except (AssetKitError, OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Verified {count} prepared files and their Bio OS selection.")


if __name__ == "__main__":
    main()
