#!/usr/bin/env python3
"""Read-only audit of local scratch, Gallery builds and prunable Git LFS cache."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTECTED_GALLERY_LOCAL = frozenset({"app", "gallery-candidate", "publication", "recovery"})
type Links = dict[tuple[int, int], tuple[os.stat_result, Counter[Path]]]
type Targets = defaultdict[Path, set[str]]


def references(repo: Path) -> dict[Path, set[str]]:
    """Literal hints for review. Dynamic readers still require a separate check."""
    found: dict[Path, set[str]] = defaultdict(set)
    pattern = r"(\.artifacts|sites/anatomy-gallery/\.local)/[A-Za-z0-9_.-]+"
    if (repo / ".git").exists():
        result = subprocess.run(
            [
                "git",
                "grep",
                "-z",
                "-I",
                "-o",
                "-E",
                pattern,
                "--",
                "*.md",
                "*.json",
                "*.toml",
                "*.yaml",
                "*.yml",
            ],
            cwd=repo,
            capture_output=True,
        )
        if result.returncode not in (0, 1) or result.stderr:
            raise RuntimeError(f"Cannot check tracked references: {os.fsdecode(result.stderr)}")
        for line in result.stdout.split(b"\n"):
            if line:
                owner, path = line.split(b"\0", 1)
                found[repo / os.fsdecode(path)].add(os.fsdecode(owner))
    for name in (".local/ultrasound/README.md", ".local/ultrasound/recovery/README.md"):
        path = repo / name
        if path.resolve() == path and path.is_file():
            for match in re.finditer(pattern, path.read_text(encoding="utf-8")):
                found[repo / match[0]].add(name)
    return found


def inspect_entry(
    path: Path, now: float, min_age_days: float, links: Links, targets: Targets
) -> dict:
    """Walk without following links. Keep inode records only for multiply linked files."""
    pending = [path]
    latest = 0.0
    size = allocated = 0
    reasons = set()
    while pending:
        item = pending.pop()
        st = item.lstat()
        latest = max(latest, st.st_mtime)
        if item.name == ".git":
            reasons.add("Git checkout")
        if stat.S_ISLNK(st.st_mode):
            target = item.resolve(strict=False)
            if not target.is_relative_to(path):
                targets[target].add(str(item))
            if item == path:
                reasons.add("symlink")
        elif stat.S_ISDIR(st.st_mode):
            pending.extend(item.iterdir())
        elif stat.S_ISREG(st.st_mode):
            if st.st_nlink > 1:
                key = (st.st_dev, st.st_ino)
                _, owners = links.setdefault(key, (st, Counter()))
                owners[path] += 1
                if owners[path] > 1:
                    continue
            else:
                allocated += st.st_blocks * 512
            size += st.st_size
    age = max(0.0, (now - latest) / 86400.0)
    return {
        "name": path.name,
        "path": str(path),
        "bytes": size,
        "ageDays": round(age, 2),
        "aged": age >= min_age_days,
        "singleLinkAllocatedBytes": allocated,
        "reasons": sorted(reasons),
    }


def totals(rows: list[dict], links: Links) -> tuple[int, int]:
    """Count logical bytes once and estimate blocks released by the entire set."""
    logical = sum(row["bytes"] for row in rows)
    allocated = sum(row["singleLinkAllocatedBytes"] for row in rows)
    paths = {Path(row["path"]) for row in rows}
    for st, owners in links.values():
        included = owners.keys() & paths
        if included:
            logical -= (len(included) - 1) * st.st_size
            if sum(owners[p] for p in included) == st.st_nlink:
                allocated += st.st_blocks * 512
    return logical, allocated


def lfs_prune_dry_run(repo: Path) -> dict:
    proc = subprocess.run(
        ["git", "lfs", "prune", "--dry-run", "--verify-remote"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    lines = [
        line.strip() for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()
    ]
    return {"exitCode": proc.returncode, "summary": lines[-1] if lines else "", "lines": lines}


def collect_report(
    repo: Path,
    *,
    min_age_days: float = 14.0,
    include_lfs_prune: bool = False,
    now: float | None = None,
) -> dict:
    ts = time.time() if now is None else now
    repo = repo.resolve()
    hints = references(repo)
    links: Links = {}
    targets: Targets = defaultdict(set)
    groups = {}
    for key, root, keep in (
        ("artifacts", repo / ".artifacts", {"recovery-cache"}),
        ("galleryLocal", repo / "sites/anatomy-gallery/.local", PROTECTED_GALLERY_LOCAL),
    ):
        if root.resolve() != root:
            raise ValueError(f"Refusing to audit a linked root: {root}")
        rows = []
        if root.exists():
            for path in sorted(root.iterdir()):
                row = inspect_entry(path, ts, min_age_days, links, targets)
                if path.name in keep:
                    row["reasons"].append("reserved")
                rows.append(row)
        groups[key] = (root, rows)

    report = {"repo": str(repo), "mode": "dry-run", "minAgeDays": min_age_days}
    all_rows = []
    for key, (root, rows) in groups.items():
        for target, owners in targets.items():
            if target.is_relative_to(root) and target != root:
                hints[root / target.relative_to(root).parts[0]].update(owners)
        for row in rows:
            row["references"] = sorted(hints[Path(row["path"])])
            row["protected"] = bool(row["reasons"] or row["references"])
        rows.sort(key=lambda row: (-row["bytes"], row["name"]))
        all_rows.extend(rows)
        review = [
            row for row in rows if not row["protected"] and (key == "galleryLocal" or row["aged"])
        ]
        label = "aged" if key == "artifacts" else "unprotected"
        size, estimate = totals(review, links)
        report[key] = {
            "count": len(rows),
            "totalBytes": totals(rows, links)[0],
            label + "Count": len(review),
            label + "Bytes": size,
            "estimatedReclaimableBytes": estimate,
            "entries": rows,
        }
    report["totalBytes"] = totals(all_rows, links)[0]
    if include_lfs_prune:
        report["lfsPrune"] = lfs_prune_dry_run(repo)
    return report


def fmt_bytes(num: int) -> str:
    value = float(num)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024.0 or unit == "TiB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{num} B"


def render_text(report: dict, *, top: int = 15) -> str:
    lines = [
        f"Local hygiene audit (dry-run, no files modified) — {report['repo']}",
        f"Unique logical size across both roots: {fmt_bytes(report['totalBytes'])}",
        "Age uses the newest entry. Estimates exclude links outside each review set.",
        "Shared filesystem blocks and open files can reduce actual savings. Check readers before deletion.",
    ]
    for key, root, label, scope in (
        ("artifacts", ".artifacts", "aged", f"aged >= {report['minAgeDays']:g}d"),
        ("galleryLocal", "sites/anatomy-gallery/.local", "unprotected", "unprotected"),
    ):
        group = report[key]
        lines.extend(
            [
                "",
                f"{root}/: {group['count']} entries, {fmt_bytes(group['totalBytes'])} unique logical",
                f"{group[label + 'Count']} {scope}: {fmt_bytes(group[label + 'Bytes'])} logical, "
                f"{fmt_bytes(group['estimatedReclaimableBytes'])} estimated reclaimable",
            ]
        )
        for row in group["entries"][:top]:
            flag = "review" if key == "galleryLocal" else "aged" if row["aged"] else "recent"
            if row["protected"]:
                flag = "keep"
            reasons = row["reasons"] + row["references"][:1]
            note = f" ({', '.join(reasons)})" if reasons else ""
            lines.append(
                f"  {fmt_bytes(row['bytes']):>10}  {row['ageDays']:5.1f}d  "
                f"[{flag:6}]  {root}/{row['name']}{note}"
            )
    if "lfsPrune" in report:
        lines.append("")
        lines.append(f"git lfs prune --dry-run --verify-remote: {report['lfsPrune']['summary']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run", action="store_true", default=True, help="Report only (always dry-run)."
    )
    parser.add_argument(
        "--min-age-days",
        type=float,
        default=14.0,
        help="Minimum age of the newest entry in a scratch tree.",
    )
    parser.add_argument("--top", type=int, default=15, help="Maximum entries shown per section.")
    parser.add_argument(
        "--lfs-prune", action="store_true", help="Also run git lfs prune --dry-run --verify-remote."
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    args = parser.parse_args(argv)
    try:
        report = collect_report(
            ROOT, min_age_days=args.min_age_days, include_lfs_prune=args.lfs_prune
        )
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(f"Audit incomplete: {error}")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report, top=args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
