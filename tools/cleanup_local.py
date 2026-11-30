#!/usr/bin/env python3
"""Read-only audit of local scratch, Gallery builds and prunable Git LFS cache."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTECTED_GALLERY_LOCAL = frozenset({"app", "gallery-candidate", "publication", "recovery"})


def entry_size_bytes(path: Path) -> int:
    if path.is_symlink():
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    seen_inodes: set[tuple[int, int]] = set()
    for dirpath, _dirnames, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            item = Path(dirpath) / name
            try:
                st = item.lstat()
            except OSError:
                continue
            if not item.is_file() or item.is_symlink():
                continue
            key = (st.st_dev, st.st_ino)
            if key in seen_inodes:
                continue
            seen_inodes.add(key)
            total += st.st_size
    return total


def scan_directory(root: Path, *, now: float, protected: frozenset[str] = frozenset()) -> list[dict]:
    if not root.is_dir():
        return []
    rows = []
    for child in sorted(root.iterdir()):
        try:
            st = child.lstat()
        except OSError:
            continue
        age_days = max(0.0, (now - st.st_mtime) / 86400.0)
        rows.append(
            {
                "name": child.name,
                "path": str(child),
                "bytes": entry_size_bytes(child),
                "ageDays": round(age_days, 1),
                "protected": child.name in protected,
            }
        )
    rows.sort(key=lambda row: (-row["bytes"], row["name"]))
    return rows


def lfs_prune_dry_run(repo: Path) -> dict:
    proc = subprocess.run(
        ["git", "lfs", "prune", "--dry-run", "--verify-remote"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    lines = [line.strip() for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
    return {"exitCode": proc.returncode, "summary": lines[-1] if lines else "", "lines": lines}


def collect_report(
    repo: Path,
    *,
    min_age_days: float = 14.0,
    include_lfs_prune: bool = False,
    now: float | None = None,
) -> dict:
    ts = time.time() if now is None else now
    artifacts = scan_directory(repo / ".artifacts", now=ts, protected=frozenset({"recovery-cache"}))
    aged_artifacts = [
        row for row in artifacts if not row["protected"] and row["ageDays"] >= min_age_days
    ]
    gallery_local = scan_directory(
        repo / "sites/anatomy-gallery/.local", now=ts, protected=PROTECTED_GALLERY_LOCAL
    )
    report = {
        "repo": str(repo),
        "mode": "dry-run",
        "minAgeDays": min_age_days,
        "artifacts": {
            "count": len(artifacts),
            "totalBytes": sum(row["bytes"] for row in artifacts),
            "agedCount": len(aged_artifacts),
            "agedBytes": sum(row["bytes"] for row in aged_artifacts),
            "entries": artifacts,
        },
        "galleryLocal": {
            "count": len(gallery_local),
            "totalBytes": sum(row["bytes"] for row in gallery_local),
            "unprotectedCount": sum(1 for row in gallery_local if not row["protected"]),
            "unprotectedBytes": sum(row["bytes"] for row in gallery_local if not row["protected"]),
            "entries": gallery_local,
        },
    }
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
    art = report["artifacts"]
    gal = report["galleryLocal"]
    lines = [
        f"Local hygiene audit (dry-run; no files modified) — {report['repo']}",
        "",
        f".artifacts/: {art['count']} entries, {fmt_bytes(art['totalBytes'])} total "
        f"({art['agedCount']} entries >= {report['minAgeDays']:.0f}d: {fmt_bytes(art['agedBytes'])})",
    ]
    for row in art["entries"][:top]:
        flag = "keep" if row["protected"] else "aged" if row["ageDays"] >= report["minAgeDays"] else "recent"
        lines.append(f"  {fmt_bytes(row['bytes']):>10}  {row['ageDays']:5.1f}d  [{flag:6}]  .artifacts/{row['name']}")
    lines.append("")
    lines.append(
        f"sites/anatomy-gallery/.local/: {gal['count']} entries, {fmt_bytes(gal['totalBytes'])} total "
        f"({gal['unprotectedCount']} unprotected: {fmt_bytes(gal['unprotectedBytes'])})"
    )
    for row in gal["entries"][:top]:
        tag = "keep" if row["protected"] else "review"
        lines.append(
            f"  {fmt_bytes(row['bytes']):>10}  {row['ageDays']:5.1f}d  [{tag:6}]  sites/anatomy-gallery/.local/{row['name']}"
        )
    if "lfsPrune" in report:
        lines.append("")
        lines.append(f"git lfs prune --dry-run --verify-remote: {report['lfsPrune']['summary']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", default=True, help="Report only (always dry-run).")
    parser.add_argument("--min-age-days", type=float, default=14.0, help="Age threshold for stale .artifacts entries.")
    parser.add_argument("--top", type=int, default=15, help="Maximum entries shown per section.")
    parser.add_argument("--lfs-prune", action="store_true", help="Also run git lfs prune --dry-run --verify-remote.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    args = parser.parse_args(argv)
    report = collect_report(ROOT, min_age_days=args.min_age_days, include_lfs_prune=args.lfs_prune)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report, top=args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
