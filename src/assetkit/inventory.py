"""Inventory footprint, exact-hash duplicate, and near-duplicate cluster reporting."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from .delivery import DeliveryGraph
from .models import AssetModel
from .registry import REVISION_STATUSES, Asset, AssetRegistry, Export, Revision

MESH_FORMATS = frozenset({"mesh", "glb", "gltf", "obj", "stl"})
GENERIC_EXPORT_IDS = frozenset(
    {
        "balanced",
        "compact",
        "display",
        "envelope",
        "export",
        "exterior",
        "full",
        "master",
        "mesh",
        "model",
        "preview",
        "reference",
        "regional",
        "relationships",
        "section",
        "surface",
        "teaching",
    }
)


class InventoryExportEntry(AssetModel):
    """One registered export flattened for inventory and duplication inspection."""

    asset_id: str
    revision_id: str
    export_id: str
    lifecycle: str
    storage_status: str
    recovery_kind: str | None = None
    owner_dir: str
    path: str
    format: str
    sha256: str | None = None
    bytes: int = 0
    triangles: int | None = None
    frame: str | None = None
    source: str | None = None
    subject: str | None = None
    consumer_count: int = 0
    stages: tuple[str, ...] = ()

    @property
    def storage_bucket(self) -> str:
        if self.storage_status in {"verified", "hydrated"}:
            return "hydrated"
        if self.storage_status in {"pointer-match", "pointer"}:
            return "pointer"
        if self.storage_status in {"missing", "recoverable"} and self.recovery_kind:
            return "recovery-only"
        return "unverified"


class ExactDuplicateGroup(AssetModel):
    """Exports sharing an identical SHA-256 across multiple repository paths."""

    sha256: str
    bytes: int
    redundant_bytes: int
    export_count: int
    exports: tuple[InventoryExportEntry, ...] = ()


class NearDuplicateCluster(AssetModel):
    """Distinct-hash mesh exports representing the same structural/part key."""

    key: str
    export_count: int
    unique_hashes: int
    active_exports: int
    asset_count: int
    total_bytes: int
    checkout_bytes: int
    min_bytes: int
    max_bytes: int
    assets: tuple[str, ...] = ()
    owner_dirs: tuple[str, ...] = ()
    donors: tuple[str, ...] = ()
    frames: tuple[str, ...] = ()
    exports: tuple[InventoryExportEntry, ...] = ()


class PayloadFootprint(AssetModel):
    """Declarations count export keys. Storage buckets count distinct paths."""

    exports: int
    paths: int
    declared_bytes: int
    unique_hash_bytes: int
    hydrated_bytes: int
    pointer_bytes: int
    recovery_only_bytes: int
    unverified_bytes: int
    checkout_bytes: int


def _footprint(entries: Sequence[InventoryExportEntry]) -> PayloadFootprint:
    # A logical revision may reuse a path. Its cache is outside the working checkout.
    paths: dict[str, InventoryExportEntry] = {}
    hashes: dict[str, int] = {}
    for entry in entries:
        paths.setdefault(entry.path, entry)
        if entry.sha256:
            hashes[entry.sha256] = entry.bytes
    sizes: dict[str, int] = defaultdict(int)
    for entry in paths.values():
        sizes[entry.storage_bucket] += entry.bytes
    return PayloadFootprint(
        exports=len(entries),
        paths=len(paths),
        declared_bytes=sum(e.bytes for e in entries),
        unique_hash_bytes=sum(hashes.values()),
        hydrated_bytes=sizes["hydrated"],
        pointer_bytes=sizes["pointer"],
        recovery_only_bytes=sizes["recovery-only"],
        unverified_bytes=sizes["unverified"],
        checkout_bytes=sizes["hydrated"] + sizes["pointer"],
    )


class AssetFootprint(AssetModel):
    """Aggregate size and revision count over the matching export keys."""

    asset_id: str
    owner_dir: str
    kind: str
    status: str | None = None
    revisions: int
    exports: int
    unique_hashes: int
    total_bytes: int
    checkout_bytes: int
    recovery_only_bytes: int
    consumer_count: int


class InventorySummary(AssetModel):
    """Top-level inventory totals for quick health and duplication triage."""

    assets: int
    revisions: int
    exports: int
    unique_hashes: int
    total_bytes: int
    exact_duplicate_groups: int
    exact_duplicate_redundant_bytes: int
    near_duplicate_clusters: int
    near_duplicate_total_bytes: int
    multi_revision_assets: int
    by_usage: dict[str, int]
    by_lifecycle: dict[str, int]
    by_storage: dict[str, int]
    footprint: PayloadFootprint
    footprint_by_lifecycle: dict[str, PayloadFootprint]


class InventoryReport(AssetModel):
    """Complete inventory, duplicate, and package-footprint report."""

    filter: str | None = None
    lifecycle: str | None = None
    summary: InventorySummary
    exact_duplicates: tuple[ExactDuplicateGroup, ...] = ()
    near_duplicates: tuple[NearDuplicateCluster, ...] = ()
    heaviest_assets: tuple[AssetFootprint, ...] = ()
    multi_revision_assets: tuple[AssetFootprint, ...] = ()


def _normalize_token(raw: str) -> str:
    token = raw.strip().lower()
    for ext in (".mesh", ".glb", ".gltf", ".obj", ".stl", ".blend"):
        if token.endswith(ext):
            token = token[: -len(ext)]
            break
    token = re.sub(r"[\s_]+", "-", token)
    token = re.sub(r"-+", "-", token).strip("-")
    return token


def _cluster_key(asset: Asset, export: Export) -> str | None:
    """Derive a high-signal structural key for near-duplicate mesh clustering."""
    if export.format.lower() not in MESH_FORMATS:
        return None
    exp_key = _normalize_token(export.id)
    if exp_key and exp_key not in GENERIC_EXPORT_IDS:
        return exp_key
    if len(export.parts) == 1:
        part_key = _normalize_token(export.parts[0].id)
        if part_key and part_key not in GENERIC_EXPORT_IDS:
            return part_key
    if asset.concepts:
        return f"concept:{_normalize_token(asset.concepts[0])}"
    return None


def _matches_filter(needle: str, asset: Asset, rev: Revision, exp: Export) -> bool:
    if not needle:
        return True
    parts_text = " ".join(f"{part.id} {part.label} {' '.join(part.concepts)}" for part in exp.parts)
    frame = exp.frame or rev.frame
    frame_name = frame.convention if frame is not None else ""
    haystack = " ".join(
        (
            asset.id,
            asset.title,
            asset.owner_dir,
            " ".join(asset.concepts),
            " ".join(asset.families),
            rev.id,
            rev.provenance.source or "",
            rev.provenance.subject or "",
            exp.id,
            exp.path,
            exp.format,
            frame_name,
            parts_text,
        )
    ).lower()
    return needle in haystack


def build_inventory(
    registry: AssetRegistry,
    delivery: DeliveryGraph,
    *,
    query: str | None = None,
    lifecycle: str | None = None,
    min_cluster_bytes: int = 0,
    cross_asset_only: bool = False,
    repo: Path | None = None,
) -> InventoryReport:
    """Analyze registry exports for footprint, exact duplicates, and near-duplicate clusters."""
    from collections import Counter

    if lifecycle is not None and lifecycle not in REVISION_STATUSES:
        raise ValueError(
            f"Unknown lifecycle {lifecycle!r}. Choose from {sorted(REVISION_STATUSES)}"
        )
    stages: dict[str, set[str]] = defaultdict(set)
    by_export_consumers: dict[str, set[str]] = defaultdict(set)
    for c in delivery.consumers:
        for pin in c.pins:
            key = f"{pin.asset_id}@{pin.revision_id}:{pin.export_id}"
            stages[key].add(pin.stage or "runtime")
            by_export_consumers[key].add(c.id)
    revisions_by_state: Counter[str] = Counter()
    needle = (query or "").strip().lower()

    entries: list[InventoryExportEntry] = []
    seen_export_keys: set[tuple[str, str, str, str]] = set()
    by_sha: dict[str, list[InventoryExportEntry]] = defaultdict(list)
    by_cluster: dict[str, list[InventoryExportEntry]] = defaultdict(list)
    asset_footprints: list[AssetFootprint] = []
    matched_revisions = 0

    for asset in sorted(registry.assets, key=lambda a: (a.owner_dir, a.id)):
        asset_entries: list[InventoryExportEntry] = []
        asset_revs: set[str] = set()
        matched_consumers: set[str] = set()
        for rev in asset.revisions:
            if lifecycle is not None and rev.status != lifecycle:
                continue
            for exp in rev.exports:
                if not _matches_filter(needle, asset, rev, exp):
                    continue
                dedup_key = (asset.id, rev.id, exp.id, exp.path)
                if dedup_key in seen_export_keys:
                    continue
                seen_export_keys.add(dedup_key)
                size = exp.bytes
                if size is None and repo is not None:
                    full = repo / exp.path
                    if full.is_file():
                        size = full.stat().st_size
                size = size or 0
                frame = exp.frame or rev.frame
                pin_key = f"{asset.id}@{rev.id}:{exp.id}"
                matched_consumers.update(by_export_consumers.get(pin_key, ()))
                entry = InventoryExportEntry(
                    stages=tuple(sorted(stages[pin_key])),
                    asset_id=asset.id,
                    revision_id=rev.id,
                    export_id=exp.id,
                    lifecycle=rev.status,
                    storage_status=exp.storage_status,
                    recovery_kind=exp.recovery.kind if exp.recovery else None,
                    owner_dir=asset.owner_dir,
                    path=exp.path,
                    format=exp.format,
                    sha256=exp.sha256,
                    bytes=size,
                    triangles=exp.triangles,
                    frame=frame.convention if frame else None,
                    source=rev.provenance.source,
                    subject=rev.provenance.subject,
                    consumer_count=len(by_export_consumers.get(pin_key, ())),
                )
                entries.append(entry)
                asset_entries.append(entry)
                asset_revs.add(rev.id)
                if entry.sha256:
                    by_sha[entry.sha256].append(entry)
                ckey = _cluster_key(asset, exp)
                if ckey is not None:
                    by_cluster[ckey].append(entry)

        if asset_entries:
            footprint = _footprint(asset_entries)
            revisions_by_state.update(r.status for r in asset.revisions if r.id in asset_revs)
            matched_revisions += len(asset_revs)
            unique_hashes = len({e.sha256 for e in asset_entries if e.sha256})
            asset_footprints.append(
                AssetFootprint(
                    asset_id=asset.id,
                    owner_dir=asset.owner_dir,
                    kind=asset.kind,
                    status=asset.status,
                    revisions=len(asset_revs),
                    exports=len(asset_entries),
                    unique_hashes=unique_hashes,
                    total_bytes=footprint.declared_bytes,
                    checkout_bytes=footprint.checkout_bytes,
                    recovery_only_bytes=footprint.recovery_only_bytes,
                    consumer_count=len(matched_consumers),
                )
            )

    exact_groups: list[ExactDuplicateGroup] = []
    for sha, group in by_sha.items():
        distinct_paths = {e.path for e in group}
        if len(distinct_paths) < 2:
            continue
        ordered = tuple(
            sorted(group, key=lambda e: (e.path, e.asset_id, e.revision_id, e.export_id))
        )
        unit_bytes = max(e.bytes for e in ordered)
        redundant = unit_bytes * (len(distinct_paths) - 1)
        exact_groups.append(
            ExactDuplicateGroup(
                sha256=sha,
                bytes=unit_bytes,
                redundant_bytes=redundant,
                export_count=len(ordered),
                exports=ordered,
            )
        )
    exact_groups.sort(key=lambda g: (-g.redundant_bytes, -g.export_count, g.sha256))

    near_clusters: list[NearDuplicateCluster] = []
    for ckey, group in by_cluster.items():
        unique_hashes = {e.sha256 for e in group if e.sha256}
        if len(unique_hashes) < 2:
            continue
        asset_ids = tuple(sorted({e.asset_id for e in group}))
        if cross_asset_only and len(asset_ids) < 2:
            continue
        total = sum(e.bytes for e in group)
        if total < min_cluster_bytes:
            continue
        ordered = tuple(
            sorted(group, key=lambda e: (-e.bytes, e.asset_id, e.revision_id, e.export_id))
        )
        sizes = [e.bytes for e in ordered]
        near_clusters.append(
            NearDuplicateCluster(
                key=ckey,
                export_count=len(ordered),
                unique_hashes=len(unique_hashes),
                active_exports=sum(1 for e in ordered if "runtime" in e.stages),
                asset_count=len(asset_ids),
                total_bytes=total,
                checkout_bytes=_footprint(group).checkout_bytes,
                min_bytes=min(sizes),
                max_bytes=max(sizes),
                assets=asset_ids,
                owner_dirs=tuple(sorted({e.owner_dir for e in ordered})),
                donors=tuple(sorted({e.source for e in ordered if e.source})),
                frames=tuple(sorted({e.frame for e in ordered if e.frame})),
                exports=ordered,
            )
        )
    near_clusters.sort(key=lambda c: (-c.checkout_bytes, -c.total_bytes, c.key))

    heaviest = sorted(
        asset_footprints, key=lambda a: (-a.checkout_bytes, -a.total_bytes, a.asset_id)
    )
    multi_rev = [a for a in heaviest if a.revisions > 1 and a.exports > 1]

    footprint = _footprint(entries)
    summary = InventorySummary(
        footprint=footprint,
        footprint_by_lifecycle={
            state: _footprint([e for e in entries if e.lifecycle == state])
            for state in sorted(revisions_by_state)
        },
        assets=len(asset_footprints),
        by_usage=dict(Counter(stage for e in entries for stage in e.stages)),
        by_lifecycle=dict(revisions_by_state),
        by_storage=dict(Counter(e.storage_bucket for e in entries)),
        revisions=matched_revisions,
        exports=len(entries),
        unique_hashes=len({e.sha256 for e in entries if e.sha256}),
        total_bytes=footprint.declared_bytes,
        exact_duplicate_groups=len(exact_groups),
        exact_duplicate_redundant_bytes=sum(g.redundant_bytes for g in exact_groups),
        near_duplicate_clusters=len(near_clusters),
        near_duplicate_total_bytes=sum(c.total_bytes for c in near_clusters),
        multi_revision_assets=len(multi_rev),
    )
    return InventoryReport(
        filter=query.strip() if query and query.strip() else None,
        lifecycle=lifecycle,
        summary=summary,
        exact_duplicates=tuple(exact_groups),
        near_duplicates=tuple(near_clusters),
        heaviest_assets=tuple(heaviest),
        multi_revision_assets=tuple(multi_rev),
    )


def _fmt_bytes(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MiB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KiB"
    return f"{num_bytes} B"


def _fmt_table(
    headers: tuple[str, ...], rows: Sequence[tuple[str, ...]], right_align: set[int]
) -> list[str]:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    lines = [
        "  ".join(
            h.rjust(widths[i]) if i in right_align else h.ljust(widths[i])
            for i, h in enumerate(headers)
        ),
        "  ".join("-" * widths[i] for i in range(len(headers))),
    ]
    for row in rows:
        lines.append(
            "  ".join(
                cell.rjust(widths[i]) if i in right_align else cell.ljust(widths[i])
                for i, cell in enumerate(row)
            )
        )
    return lines


def _compact_list(items: tuple[str, ...], max_items: int = 3) -> str:
    if not items:
        return "-"
    shown = list(items[:max_items])
    if len(items) > max_items:
        shown.append(f"+{len(items) - max_items}")
    return ", ".join(shown)


def format_inventory_report(
    report: InventoryReport,
    *,
    limit: int = 15,
    dupes_only: bool = False,
    verbose: bool = False,
) -> str:
    """Render an InventoryReport as a concise, human-readable terminal table."""
    s = report.summary
    title = "AssetKit Inventory"
    if report.lifecycle:
        title += f" ({report.lifecycle})"
    if report.filter:
        title += f" (filter: {report.filter!r})"
    out: list[str] = [
        title,
        "=" * len(title),
        f"Revision lifecycle: {s.by_lifecycle}",
        f"Export uses (overlap): {s.by_usage}",
        (
            f"Assets: {s.assets}  Revisions: {s.revisions}  Exports: {s.exports}  "
            f"Unique hashes: {s.unique_hashes} ({_fmt_bytes(s.footprint.unique_hash_bytes)})"
        ),
        (
            f"Exact hash duplicates: {s.exact_duplicate_groups} groups "
            f"({_fmt_bytes(s.exact_duplicate_redundant_bytes)} redundant)  |  "
            f"Near-duplicate clusters: {s.near_duplicate_clusters} "
            f"({_fmt_bytes(s.near_duplicate_total_bytes)})  |  "
            f"Multi-revision assets: {s.multi_revision_assets}"
        ),
    ]

    totals = [*s.footprint_by_lifecycle.items(), ("All", s.footprint)]
    out.append("")
    out.extend(
        _fmt_table(
            (
                "Lifecycle",
                "Exports",
                "Declared",
                "Paths",
                "Hydrated",
                "Pointers",
                "Recovery only",
                "Unverified",
            ),
            [
                (
                    label,
                    str(f.exports),
                    _fmt_bytes(f.declared_bytes),
                    str(f.paths),
                    _fmt_bytes(f.hydrated_bytes),
                    _fmt_bytes(f.pointer_bytes),
                    _fmt_bytes(f.recovery_only_bytes),
                    _fmt_bytes(f.unverified_bytes),
                )
                for label, f in totals
            ],
            set(range(1, 8)),
        )
    )
    out.append("Declared counts export keys. Storage counts paths once and excludes caches.")

    def _slice[T](seq: tuple[T, ...]) -> tuple[T, ...]:
        return seq if limit <= 0 else seq[:limit]

    out.append("")
    out.append("Exact Hash Duplicates (same SHA-256 at multiple paths)")
    if not report.exact_duplicates:
        out.append("  None.")
    else:
        shown = _slice(report.exact_duplicates)
        for group in shown:
            out.append(
                f"  {group.sha256[:10]}  {_fmt_bytes(group.bytes)} each  "
                f"({_fmt_bytes(group.redundant_bytes)} redundant across {group.export_count} exports)"
            )
            for exp in group.exports:
                out.append(
                    f"    - {exp.asset_id}@{exp.revision_id}:{exp.export_id}  "
                    f"({exp.path})  [{exp.consumer_count} uses]"
                )
        if limit > 0 and len(report.exact_duplicates) > limit:
            out.append(f"  ... {len(report.exact_duplicates) - limit} more groups (use --limit 0)")

    out.append("")
    out.append("Near-Duplicate Mesh Clusters (same part/structure key, distinct hashes)")
    if not report.near_duplicates:
        out.append("  None.")
    else:
        shown = _slice(report.near_duplicates)
        rows = [
            (
                c.key,
                str(c.export_count),
                str(c.unique_hashes),
                f"{c.active_exports}/{c.export_count}",
                str(c.asset_count),
                _fmt_bytes(c.total_bytes),
                _fmt_bytes(c.checkout_bytes),
                _compact_list(c.frames, 2),
                _compact_list(c.owner_dirs, 3),
            )
            for c in shown
        ]
        out.extend(
            _fmt_table(
                (
                    "Cluster",
                    "Exports",
                    "Hashes",
                    "Runtime",
                    "Assets",
                    "Declared",
                    "Checkout",
                    "Frames",
                    "Packages",
                ),
                rows,
                {1, 2, 3, 4, 5, 6},
            )
        )
        if verbose or report.filter:
            for c in shown:
                out.append(f"  [{c.key}]")
                for exp in c.exports:
                    sha = (exp.sha256 or "-")[:10]
                    frame = exp.frame or "-"
                    out.append(
                        f"    - {exp.asset_id}@{exp.revision_id}:{exp.export_id}  "
                        f"{_fmt_bytes(exp.bytes)}  {sha}  {frame}  "
                        f"[{exp.lifecycle}, {exp.storage_bucket}, {exp.consumer_count} uses]"
                    )
        if limit > 0 and len(report.near_duplicates) > limit:
            out.append(f"  ... {len(report.near_duplicates) - limit} more clusters (use --limit 0)")

    if not dupes_only:
        for heading, assets in (
            ("Heaviest Assets by checkout size", report.heaviest_assets),
            ("Multi-Revision Assets", report.multi_revision_assets),
        ):
            out.extend(["", heading])
            if not assets:
                out.append("  None.")
                continue
            rows = [
                (
                    a.asset_id,
                    str(a.revisions),
                    str(a.exports),
                    str(a.consumer_count),
                    _fmt_bytes(a.total_bytes),
                    _fmt_bytes(a.checkout_bytes),
                    _fmt_bytes(a.recovery_only_bytes),
                )
                for a in _slice(assets)
            ]
            out.extend(
                _fmt_table(
                    ("Asset", "Revs", "Exports", "Uses", "Declared", "Checkout", "Recovery only"),
                    rows,
                    set(range(1, 7)),
                )
            )
            if limit > 0 and len(assets) > limit:
                out.append(f"  ... {len(assets) - limit} more assets (use --limit 0)")

    return "\n".join(out) + "\n"
