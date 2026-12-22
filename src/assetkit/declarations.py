"""Decode package-owned declarations and bind portable input identities."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from med_assets.artifacts import unique_keys

from .blobs import inspect_mesh, verify
from .entities import (
    ASSET_KINDS,
    REGISTRATION_STATES,
    REVISION_STATUSES,
    Asset,
    BytePin,
    CoordinateFrame,
    Export,
    ExportRef,
    Part,
    Provenance,
    Revision,
    SpatialFrame,
    VoxelGrid,
    _byte_pin,
    ref_byte_pin,
    scoped_whole_packed_export,
)
from .errors import AssetKitError
from .package_records import PackageOwners, PackagePaths, record_assets
from .recovery import (
    parse_recovery,
    record_recoveries,
)


def _rel(repo: Path, path: Path) -> str:
    return path.resolve().relative_to(repo.resolve()).as_posix()


def _build_spatial(
    *,
    units: str | None = None,
    axes: tuple[str, ...] = (),
    laterality: str | None = None,
    source_frame: str | None = None,
    frame: str | None = None,
    transform: tuple[float, ...] | None = None,
    transform_evidence: str | None = None,
) -> SpatialFrame | None:
    if not any((units, axes, laterality, source_frame, frame, transform, transform_evidence)):
        return None
    return SpatialFrame(
        units=units,
        axes=axes,
        laterality=laterality,
        source_frame=source_frame,
        frame=frame,
        transform=transform,
        transform_evidence=transform_evidence,
    )


def _parse_provenance(data: dict[str, Any] | None) -> Provenance:
    if not data:
        return Provenance()
    frame = data.get("spatial") or data
    transform = frame.get("transform")
    spatial = _build_spatial(
        units=frame.get("units"),
        axes=tuple(frame.get("axes", ())),
        laterality=frame.get("laterality"),
        source_frame=frame.get("sourceFrame") or frame.get("source_frame"),
        frame=frame.get("frame"),
        transform=tuple(float(v) for v in transform) if transform is not None else None,
        transform_evidence=frame.get("transformEvidence") or frame.get("transform_evidence"),
    )
    return Provenance(
        source=data.get("source"),
        subject=data.get("subject"),
        license=data.get("license"),
        registration=data.get("registration", "unknown"),
        registration_note=data.get("registrationNote") or data.get("registration_note"),
        spatial=spatial,
        derived_from=data.get("derivedFrom") or data.get("derived_from"),
        limits=tuple(data.get("limits", ())),
    )


def _declared_refs(value: object, context: str) -> Iterable[tuple[ExportRef, BytePin | None]]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"ref", "sourceRef", "exportRef"}:
                ref = ExportRef.from_json(child, context=context)
                yield ref, ref_byte_pin(value, f"{ref.key} in {context}")
            elif key != "recovery":
                yield from _declared_refs(child, context)
    elif isinstance(value, list):
        for child in value:
            yield from _declared_refs(child, context)


def read_records(
    repo: Path,
    record_paths: Iterable[Path],
    owners: frozenset[Path],
    *,
    inspect_glbs: bool,
    declaration_only: bool = False,
    observe_payloads: bool = True,
    catalog: PackageOwners | None = None,
    pending_record: tuple[str, dict[str, Any]] | None = None,
    strict_exports: bool = False,
) -> tuple[list[Asset], list[tuple[ExportRef, BytePin | None, str]]]:
    assets: list[Asset] = []
    dependencies: list[tuple[ExportRef, BytePin | None, str]] = []
    catalog = catalog or PackageOwners(repo)
    for record_path in record_paths:
        owner = _rel(repo, record_path)
        try:
            document = (
                pending_record[1]
                if pending_record and pending_record[0] == owner
                else json.loads(record_path.read_bytes(), object_pairs_hook=unique_keys)
            )
            _, rows = record_assets(document, owner)
            paths = PackagePaths(repo, record_path.parent, owners, catalog)
            paths.validate(document)
            dependencies.extend((ref, pin, owner) for ref, pin in _declared_refs(document, owner))
            for row in rows:
                record_recoveries(repo, row, owner, paths=paths, declaration_only=declaration_only)
                assets.append(
                    _record_asset(
                        repo,
                        record_path,
                        row,
                        paths,
                        observe_payloads=observe_payloads and not declaration_only,
                        inspect_glbs=inspect_glbs,
                        strict_exports=strict_exports,
                    )
                )
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise AssetKitError(f"Invalid declaration {owner}: {exc}") from exc
    return assets, dependencies


def _record_asset(
    repo: Path,
    record_path: Path,
    doc: dict[str, Any],
    paths: PackagePaths,
    *,
    observe_payloads: bool,
    inspect_glbs: bool,
    strict_exports: bool,
) -> Asset:
    owner_dir = _rel(repo, record_path.parent)
    asset_id = doc["assetId"]
    if "status" in doc:
        raise AssetKitError(f"Lifecycle belongs on revisions of {asset_id}")
    raw_kind = str(doc.get("kind", "model"))
    kind = raw_kind if raw_kind in ASSET_KINDS else "model"

    concepts = tuple(
        str(c["conceptId"])
        for c in doc.get("concepts", [])
        if isinstance(c, dict) and c.get("conceptId")
    )
    sources_by_id: dict[str, dict[str, Any]] = {
        str(s["sourceId"]): s
        for s in doc.get("sources", [])
        if isinstance(s, dict) and s.get("sourceId")
    }
    parts_by_id: dict[str, dict[str, Any]] = {
        str(p["partId"]): p for p in doc.get("parts", []) if isinstance(p, dict) and p.get("partId")
    }

    def frame_from(value: object) -> CoordinateFrame | None:
        if not isinstance(value, dict):
            return None
        return CoordinateFrame.model_validate(paths.frame(value))

    revisions: list[Revision] = []
    for rev_row in doc.get("revisions", []):
        if not isinstance(rev_row, dict) or not rev_row.get("revisionId"):
            if strict_exports:
                raise AssetKitError(f"Missing revisionId in {asset_id}")
            continue
        rev_id = str(rev_row["revisionId"])
        rev_status = str(rev_row.get("status", "draft"))
        if rev_status not in REVISION_STATUSES:
            raise AssetKitError(f"Invalid revision status '{rev_status}' in {asset_id}@{rev_id}")

        src_ids = [str(s) for s in rev_row.get("sourceIds", []) if isinstance(s, str)]
        primary_src = sources_by_id.get(src_ids[0]) if src_ids else None
        limits: list[str] = []
        for sid in src_ids:
            src = sources_by_id.get(sid)
            if src:
                limits.extend(str(x) for x in src.get("limitations", []) if isinstance(x, str))

        rev_part_regs = {
            parts_by_id[str(pid)].get("registration")
            for pid in rev_row.get("partIds", [])
            if str(pid) in parts_by_id
        }
        valid_regs = {r for r in rev_part_regs if r in REGISTRATION_STATES}
        rev_reg = (
            next(iter(valid_regs))
            if len(rev_part_regs) == 1 and len(valid_regs) == 1
            else "unknown"
        )

        source = primary_src.get("path") or primary_src.get("title") if primary_src else None
        if primary_src:
            if "ref" in primary_src:
                source = ExportRef.from_json(primary_src["ref"], context=asset_id).key
            elif "path" in primary_src:
                source = paths.member(primary_src["path"])
        rev_prov = Provenance(
            source=source,
            subject=primary_src.get("subject") if primary_src is not None else None,
            license=(
                str(primary_src["license"])
                if primary_src is not None and primary_src.get("license")
                else None
            ),
            registration=rev_reg,
            limits=tuple(limits),
        )

        exports: list[Export] = []
        rev_frame = rev_row.get("frame")
        seen_eids: set[str] = set()
        for exp_row in rev_row.get("exports", []):
            if not isinstance(exp_row, dict):
                raise AssetKitError(f"Expected an export object in {asset_id}@{rev_id}")
            eid = exp_row.get("id")
            context = f"{asset_id}@{rev_id}:{eid}"
            recovery = None
            if "path" in exp_row:
                raise AssetKitError(f"Use localPath for v2 export {context}")
            exp_path = paths.relative(exp_row["localPath"]) if "localPath" in exp_row else ""
            if not isinstance(eid, str) or not eid.strip():
                raise AssetKitError(f"Missing export id in {context}")
            if "recovery" in exp_row:
                pin = _byte_pin(context, exp_row.get("sha256"), exp_row.get("bytes"))
                recovery = parse_recovery(exp_row["recovery"], context, sha256=pin.sha256)
            if not (exp_path or recovery):
                raise AssetKitError(f"Missing locator for {context}")
            if eid in seen_eids:
                raise AssetKitError(f"Duplicate export id {context}")
            seen_eids.add(eid)
            pin = _byte_pin(context, exp_row.get("sha256"), exp_row.get("bytes"))
            chk = (
                verify(repo, exp_path, pin.sha256, pin.bytes)
                if observe_payloads and exp_path
                else None
            )
            if (
                strict_exports
                and chk is not None
                and chk.status not in {"verified", "pointer-match"}
                and (chk.status != "missing" or recovery is None)
            ):
                raise AssetKitError(
                    f"Export {context} at {exp_path}: {chk.status}. "
                    f"Expected SHA-256 {pin.sha256}, {pin.bytes} bytes. "
                    f"Observed SHA-256 {chk.sha256}, {chk.bytes} bytes."
                )
            tris = exp_row.get("triangles")
            node_tris: dict[str, int] = {}
            if (
                inspect_glbs
                and exp_path.endswith(".glb")
                and chk is not None
                and chk.status in {"verified", "hydrated"}
            ):
                stats = inspect_mesh(repo, exp_path)
                if stats is not None:
                    tris = tris if tris is not None else stats.triangles
                    node_tris = stats.node_triangles

            frame = frame_from(exp_row.get("frame", rev_frame))
            part_ids = exp_row.get("partIds", [])
            whole_packed = bool(exp_path) and scoped_whole_packed_export(exp_path, frame, part_ids)
            exp_parts: list[Part] = []
            for pid in part_ids:
                prow = parts_by_id.get(str(pid))
                if prow is None:
                    continue
                selectors = (
                    ()
                    if whole_packed
                    else tuple(str(s) for s in prow.get("selectors", []) if isinstance(s, str))
                )
                part_tris = None
                if node_tris:
                    for sel in selectors:
                        if sel in node_tris:
                            part_tris = node_tris[sel]
                            break
                raw_reg = prow.get("registration")
                reg_state = raw_reg if raw_reg in REGISTRATION_STATES else "unknown"
                reg_note = (
                    str(raw_reg)
                    if isinstance(raw_reg, str) and raw_reg not in REGISTRATION_STATES
                    else None
                )
                exp_parts.append(
                    Part(
                        id=str(prow["partId"]),
                        label=str(prow.get("label", prow["partId"])),
                        selectors=selectors,
                        concepts=tuple(
                            str(c) for c in prow.get("conceptIds", []) if isinstance(c, str)
                        ),
                        triangles=part_tris or prow.get("triangles"),
                        bytes=prow.get("bytes"),
                        selectable=prow.get("selectable", not prow.get("contextOnly", False)),
                        context_only=prow.get("contextOnly", False),
                        provenance=_parse_provenance(prow["provenance"])
                        if "provenance" in prow
                        else Provenance(
                            source=ExportRef.from_json(prow["sourceRef"], context=asset_id).key
                            if "sourceRef" in prow
                            else paths.member(prow["sourcePath"])
                            if prow.get("sourcePath")
                            else prow.get("sourcePath"),
                            registration=reg_state,
                            registration_note=reg_note,
                            spatial=_build_spatial(
                                source_frame=prow.get("sourceFrame"),
                                frame=prow.get("frame"),
                                transform_evidence=prow.get("transformEvidence"),
                            ),
                        ),
                    )
                )

            exports.append(
                Export(
                    id=eid,
                    path=exp_path,
                    format=str(exp_row.get("format") or Path(exp_path).suffix.lstrip(".") or "bin"),
                    role=str(exp_row.get("role", "teaching-mesh")),
                    variant=str(exp_row.get("variant", "normal")),
                    sha256=exp_row.get("sha256"),
                    bytes=exp_row.get("bytes"),
                    triangles=tris,
                    storage_status=chk.status if chk is not None else "unverified",
                    parts=tuple(exp_parts),
                    voxel_grid=VoxelGrid.model_validate(exp_row["voxelGrid"])
                    if exp_row.get("voxelGrid") is not None
                    else None,
                    frame=frame,
                    recovery=recovery,
                    qualified_poses=exp_row.get("qualifiedPoses"),
                )
            )

        revisions.append(
            Revision(
                id=rev_id,
                status=rev_status,
                recipe=paths.relative(rev_row["recipe"])
                if rev_row.get("recipe")
                else rev_row.get("recipe"),
                provenance=_parse_provenance(rev_row["provenance"])
                if "provenance" in rev_row
                else rev_prov,
                capabilities=tuple(rev_row.get("capabilities", [])),
                exports=tuple(exports),
                frame=frame_from(rev_frame),
                release_version=rev_row.get("releaseVersion"),
                retention_reason=rev_row.get("retentionReason"),
                geometry_variant=rev_row.get("geometryVariant"),
                source_refs=tuple(
                    ExportRef.from_json(sources_by_id[sid]["ref"], context=asset_id)
                    for sid in src_ids
                    if "ref" in sources_by_id.get(sid, {})
                ),
            )
        )

    return Asset(
        id=asset_id,
        title=str(doc.get("title", asset_id)),
        kind=kind,
        owner_dir=owner_dir,
        concepts=concepts,
        families=tuple(doc.get("families", [])),
        revisions=tuple(revisions),
        source_manifest=_rel(repo, record_path),
        unresolved=tuple(str(u) for u in doc.get("unresolved", []) if isinstance(u, str)),
        default_revision=doc.get("defaultRevision"),
        package_schema=2,
    )
