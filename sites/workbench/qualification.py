"""Inspect historical qualification evidence from the command line."""

import argparse
import csv
import sys
from dataclasses import asdict
from pathlib import Path

from med_assets.contracts.generated import QualificationReport, QualificationView
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.checks import list_checks
from med_assets.ultrasound.qualification.ledger import encode
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.baseline import open_baseline
from sites.workbench.regional_player import REPO


def print_report(
    report: QualificationReport, *, gate: str | None, only_blocking: bool, as_csv: bool
) -> bool:
    """Filter observations after evaluation. Keep the original snapshot and gate outcomes."""
    rows: list[QualificationView] = []
    blocked = False
    for row in report["views"]:
        checks = [c for c in row["checks"] if not gate or c["gate"] == gate]
        problems = [c for c in checks if c["status"] not in ("PASS", "NA", "EXEMPT")]
        blocked |= bool(problems)
        if not only_blocking or problems:
            rows.append({**row, "checks": problems if only_blocking else checks})
    if as_csv:
        columns = ("gate", "id", "status", "observation", "action")
        writer = csv.writer(sys.stdout)
        writer.writerow(("snapshot", "profile", "viewId", "chapter", "scope", "capture", *columns))
        for row in rows:
            for check in row["checks"]:
                writer.writerow(
                    (
                        report["snapshot"],
                        report["profile"],
                        row["viewId"],
                        row["chapter"],
                        row["scope"],
                        row["selection"]["identity"],
                        *(check[k] for k in columns),
                    )
                )
    else:
        print(encode(dict(report, views=rows)).decode())
    return blocked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report",))
    parser.add_argument(
        "--inputs",
        type=Path,
        help="Prepared input directory or local lesson checkout",
    )
    parser.add_argument("--baseline", type=Path, help="Historical installation")
    parser.add_argument("--view", help="Report only this view or its historical alias")
    parser.add_argument("--gate", choices=sorted({c.gate for c in list_checks()}))
    parser.add_argument("--only-blocking", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on unresolved checks")
    parser.add_argument("--csv", action="store_true")
    parser.add_argument("--list-checks", action="store_true")
    args = parser.parse_args()
    if args.list_checks:
        if any(
            (
                args.baseline,
                args.view,
                args.csv,
                args.strict,
                args.only_blocking,
            )
        ):
            parser.error("--list-checks describes requirements without a mounted report")
        print(
            encode(
                [asdict(c) for c in list_checks() if not args.gate or args.gate == c.gate]
            ).decode()
        )
        return
    if not args.inputs:
        parser.error("--inputs is required")

    inputs = args.inputs.resolve()
    store = media = None
    try:
        if args.baseline:
            _, store, media = open_baseline(inputs, args.baseline.resolve())
        snapshot, _ = assemble(REPO, inputs, store, media)
        report = qualify(snapshot, view_id=args.view)
        blocked = print_report(
            report, gate=args.gate, only_blocking=args.only_blocking, as_csv=args.csv
        )
        if args.strict and blocked:
            raise SystemExit(1)
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
