#!/usr/bin/env python3
"""Stage retiring Git LFS bytes for a deferred, reviewed Object Library backup."""

import argparse
import subprocess
from collections import Counter
from pathlib import Path

import archive_collection as archive
from backup_stage import read, unique_blobs


def print_summary(entries: list[dict]) -> None:
    distinct = unique_blobs(entries)
    print(f"{len(entries)} original paths, {len(distinct)} distinct blobs, "
          f"{sum(entry['bytes'] for entry in distinct.values()):,} unique staged bytes")
    for batch, count in sorted(Counter(entry["batch"] for entry in entries).items()):
        print(f"  {batch}: {count} paths")
    for indexed, label in ((True, "Gallery delivery index"), (False, "Non-Gallery-R2")):
        group = [entry for entry in entries if entry["inDeliveryIndex"] is indexed]
        size = sum(entry["bytes"] for entry in unique_blobs(group).values())
        print(f"  {label}: {len(group)} paths, {size:,} unique bytes within this group")


def main(argv=None, *, root: Path = archive.ROOT) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="Verify and stage hydrated LFS payloads")
    add.add_argument("--batch", required=True)
    add.add_argument("--reason", required=True)
    add.add_argument("--rights-evidence", required=True, help="Public rights evidence as path:... or note:...")
    paths = add.add_mutually_exclusive_group(required=True)
    paths.add_argument("--path", action="append", help="Exact source path, repeat as needed")
    paths.add_argument("--paths-file", type=Path, help="JSON inventory or one literal path per line")
    commands.add_parser("list", help="Summarize the tracked staging ledger")
    verify = commands.add_parser("verify", help="Check the ledger and, when available, staged blobs")
    modes = verify.add_mutually_exclusive_group()
    modes.add_argument("--blobs", action="store_true", help="Require and hash every staged blob")
    modes.add_argument("--metadata-only", action="store_true", help="Check the ledger without local blobs")
    plan = commands.add_parser("plan-flush", help="Build a hash-pinned plan for the complete staging ledger")
    plan.add_argument("--collection", required=True)
    args = parser.parse_args(argv)
    root = root.resolve()
    try:
        if args.command == "add":
            names = args.path if args.paths_file is None else archive.read_inventory(root, args.paths_file)
            result = archive.add_to_stage(root, names, args.batch, args.reason, args.rights_evidence)
            print(f"Verified and staged {len(result)} original paths for {args.batch}")
        elif args.command == "list":
            print_summary(archive.verify_stage(root, blobs=False).entries)
        elif args.command == "verify":
            blobs = True if args.blobs else False if args.metadata_only else None
            ledger = archive.verify_stage(root, blobs=blobs)
            print(f"Verified backup-stage ledger with {len(ledger.entries)} original paths")
        elif args.command == "plan-flush":
            if not archive.COLLECTION.fullmatch(args.collection):
                raise ValueError("Collection ID must use lowercase letters, digits and internal hyphens")
            output = archive.PLAN_ROOT / args.collection
            result = archive.make_plan(root, args.collection, [], None, archive.MAX_MIB, output, ledger=read(root))
            print(f"Dry-run plan {result['planSha256']} at {root / output}")
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Backup stage refused: {error}\n")


if __name__ == "__main__":
    main()
