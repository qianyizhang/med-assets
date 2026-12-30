"""Explicit composition of repository consumer readers."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from .bio_os import bio_os_consumers
from .delivery import Consumer, DeliveryGraph, Pin, Requirement
from .discovery import manifests
from .errors import AssetKitError
from .guides import guide_consumers
from .portable import portable_consumers
from .registry import AssetRegistry, BytePin, ExportRef, RecordExportRef, ref_byte_pin
from .ultrasound import (
    EXTERIOR_ATLAS_CONFIG,
    GALLERY_REFERENCE_CONFIG,
    TORSO_SLOT,
    SweepSceneAssetRef,
    check_sweep_mesh_fit,
    read_exterior_atlas,
    read_gallery_references,
    standalone_mesh_slots,
)


def _recipe_consumer(
    consumer_id: str, title: str, owner: str, refs: Iterable[RecordExportRef]
) -> Consumer:
    return Consumer(
        id=consumer_id,
        title=title,
        kind="other",
        owner_path=owner,
        pins=tuple(
            Pin(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                stage="recipe",
                record=ref.record,
            )
            for ref in refs
        ),
    )


def _body_systems_consumers(repo: Path, registry: AssetRegistry | None) -> Iterable[Consumer]:
    from .body_systems import DISPLAY_INDEX, REPLAY_BINDINGS

    if not ((repo / DISPLAY_INDEX).is_file() or (repo / REPLAY_BINDINGS).is_file()):
        return ()
    from .body_systems import PELVIC_EXPORTS, REPLAY_BINDINGS, read_body_systems

    replay, actions = read_body_systems(repo, registry)
    sources = {source.path: source for source in replay.inputs}
    for plate in replay.plates:
        pins = []
        for item in replay.scenes[plate.scene].inputs:
            ref = sources[item.path].ref
            if ref is not None:
                pins.append(
                    Pin(
                        asset_id=ref.asset,
                        revision_id=ref.revision,
                        export_id=ref.export,
                        sha256=item.sha256,
                        stage="recipe",
                        record=ref.record,
                    )
                )
        if pins:
            yield Consumer(
                id=f"{plate.consumer_id}:replay",
                title=f"Body Systems · {plate.id} render inputs",
                kind="lesson-stop",
                owner_path=REPLAY_BINDINGS,
                pins=tuple(pins),
            )
    for action in actions:
        yield Consumer(
            id=action.consumer_id,
            title=f"Body Systems · {action.id} 3D layers",
            kind="lesson-stop",
            owner_path=PELVIC_EXPORTS,
            pins=(
                Pin(
                    asset_id=action.ref.asset,
                    revision_id=action.ref.revision,
                    export_id=action.ref.export,
                    sha256=action.sha256,
                    parts=action.parts,
                    registration="native",
                    record=action.ref.record,
                ),
            ),
        )


def _respiratory_motion(repo: Path, registry: AssetRegistry | None) -> Iterable[Consumer]:
    """Project the Workshop recipe's existing input pins, without registering its clips."""
    owner = "body/breathing/animation-manifest.json"
    if not (repo / owner).is_file():
        return
    registry = registry or AssetRegistry.load(repo)
    pins = []
    for row in _read_json(repo / owner)["assets"]:
        if row["id"] == "diaphragm":
            continue
        source = row["staticExport"]
        ref = ExportRef(
            asset="anatomy:workshop:s1233-body", revision="r1", export=row["id"].replace("_", "-")
        )
        base = registry.require_export(ref, expected=BytePin(source["sha256"], source["bytes"]))
        asset = registry.get(ref.asset)
        assert asset is not None
        if base.local_path != repo / asset.owner_dir / source["file"]:
            raise AssetKitError(f"Workshop recipe file differs from {ref.key}")
        pins.append(
            Pin(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                stage="recipe",
                sha256=source["sha256"],
                record=asset.source_manifest,
            )
        )
    yield Consumer(
        id="workshop:recipe:breathing",
        title="Workshop respiratory motion",
        kind="other",
        owner_path=owner,
        pins=tuple(pins),
    )


def _gallery_consumers(repo: Path, registry: AssetRegistry | None) -> Iterable[Consumer]:
    from .gallery import ADMISSION, CANDIDATE_READER

    if not ((repo / ADMISSION).is_file() or (repo / CANDIDATE_READER).is_file()):
        return ()
    from .gallery import ADMISSION, read_library_admission

    if registry is None:
        registry = AssetRegistry.load(repo)
    pins_by_route: dict[str, list[Pin]] = {}
    for row in read_library_admission(repo, registry).paths.values():
        if row.ref is None:
            continue
        asset = registry.get(row.ref.asset)
        assert asset is not None  # The admission already resolved this exact ref.
        pin = Pin(
            asset_id=row.ref.asset,
            revision_id=row.ref.revision,
            export_id=row.ref.export,
            sha256=row.sha256,
            stage="catalog",
            record=asset.source_manifest,
        )
        for route in sorted({reader.route for reader in row.readers}):
            # A route can use the same file as both family media and a
            # recommended revision. Keep both roles on one catalog dependency.
            roles = tuple(sorted({r.role for r in row.readers if r.route == route}))
            pins_by_route.setdefault(route, []).append(pin.model_copy(update={"contexts": roles}))
    for route, pins in sorted(pins_by_route.items()):
        yield Consumer(
            id=f"gallery:candidate:{route}",
            title=f"Anatomy Gallery · {route}",
            kind="site",
            owner_path=ADMISSION,
            pins=tuple(pins),
        )


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AssetKitError(f"Invalid JSON in {path}: {exc}") from exc


def _load_native_consumers(repo: Path) -> list[Consumer]:
    consumers: list[Consumer] = []
    for manifest in manifests(repo, "consumer.json"):
        owner_path = manifest.resolve().relative_to(repo).as_posix()
        doc = _read_json(manifest)
        for row in doc.get("consumers", []):
            reqs = tuple(
                Requirement(
                    id=r["id"],
                    description=r.get("description", r["id"]),
                    status=r.get("status", "open-gap"),
                    concepts=tuple(r.get("concepts", (r["concept"],) if r.get("concept") else ())),
                    parts=tuple(r.get("parts", ())),
                    variant=r.get("variant"),
                    subject=r.get("subject"),
                    capabilities=tuple(r.get("capabilities", ())),
                )
                for r in row.get("requirements", [])
            )
            pins = tuple(
                Pin(
                    asset_id=p["asset"],
                    revision_id=p["revision"],
                    export_id=p["export"],
                    requirement_id=p.get("requirement"),
                    parts=tuple(p.get("parts", ())),
                    sha256=p.get("sha256"),
                    registration=p.get("registration", "unknown"),
                    transform=tuple(float(v) for v in p["transform"])
                    if p.get("transform") is not None
                    else None,
                    limits=tuple(p.get("limits", ())),
                )
                for p in row.get("pins", [])
            )
            consumers.append(
                Consumer(
                    id=row["id"],
                    title=row.get("title", row["id"]),
                    kind=row.get("kind", "other"),
                    owner_path=owner_path,
                    requirements=reqs,
                    pins=pins,
                    local_files=tuple(row.get("localFiles", ())),
                )
            )
    return consumers


def ultrasound_sweep_consumers(repo: Path, registry: AssetRegistry) -> list[Consumer]:
    return [c for c in _study_consumers(repo, registry) if c.kind == "ultrasound-sweep"]


def _study_consumers(root: Path, registry: AssetRegistry | None) -> list[Consumer]:
    consumers = _load_native_consumers(root)
    consumers.extend(_load_ultrasound_sweep_consumers(root, {c.id for c in consumers}, registry))
    if (root / EXTERIOR_ATLAS_CONFIG).is_file():
        atlas = read_exterior_atlas(root)
        consumers.append(
            _recipe_consumer(
                "ultrasound:recipe:exterior-atlas",
                "BodyParts3D exterior recipe inputs",
                EXTERIOR_ATLAS_CONFIG,
                atlas.inputs(),
            )
        )
    if (root / GALLERY_REFERENCE_CONFIG).is_file():
        references = read_gallery_references(root)
        consumers.extend(
            (
                _recipe_consumer(
                    "ultrasound:recipe:gallery-reference-assets",
                    "Ultrasound workbench Gallery reference recipe",
                    GALLERY_REFERENCE_CONFIG,
                    (donor.ref for donor in references.donors),
                ),
                _recipe_consumer(
                    "ultrasound:recipe:breast-acquisition",
                    "Breast and nipple sweep acquisition recipe",
                    GALLERY_REFERENCE_CONFIG,
                    (references.mammary().ref,),
                ),
            )
        )
    return consumers


def _load_ultrasound_sweep_consumers(
    repo: Path, existing_ids: set[str], registry: AssetRegistry | None
) -> list[Consumer]:
    consumers: list[Consumer] = []
    us_dir = repo / "experiments/ultrasound-sweep"
    if not us_dir.is_dir():
        return consumers
    for track_file in sorted(us_dir.glob("*-track*.json")):
        doc = _read_json(track_file)
        common = doc.get("common", doc.get("shared", {}))
        stages = doc.get("stages", {})
        owner = track_file.resolve().relative_to(repo).as_posix()
        sweeps = doc.get("sweeps", doc.get("tracks", [doc]))
        for sweep in sweeps:
            if not isinstance(sweep, dict) or not sweep.get("id"):
                continue
            defaults = common | stages.get(sweep.get("pregnancyStage"), {})
            scene_assets = sweep.get("sceneAssets", defaults.get("sceneAssets", {}))
            if not scene_assets:
                continue
            cid = f"ultrasound:sweep:{track_file.stem}:{sweep['id']}"
            if cid in existing_ids:
                continue
            existing_ids.add(cid)
            case = sweep.get("case", defaults.get("case"))
            parts = standalone_mesh_slots(
                (
                    *sweep.get("parts", defaults.get("parts", [])),
                    *sweep.get("extraParts", []),
                )
            )
            reqs = tuple(
                Requirement(
                    id=f"part:{p}",
                    description=f"Ultrasound sweep anatomy part '{p}'",
                    status="provisional",
                    parts=(p,),
                    subject=case,
                )
                for p in parts
            )
            exact_refs = {
                part: SweepSceneAssetRef.model_validate(raw) for part, raw in scene_assets.items()
            }
            if registry is None:
                registry = AssetRegistry.load(repo)
            for slot, ref in exact_refs.items():
                resolved = registry.resolve_export(ref.asset, ref.revision, ref.export)
                if resolved is None:
                    if slot == TORSO_SLOT:
                        raise AssetKitError(f"{sweep['id']}: missing AssetKit torso export")
                    continue
                asset, _, export = resolved
                check_sweep_mesh_fit(
                    repo,
                    asset,
                    export,
                    slot=slot,
                    case=case,
                    sweep=sweep["id"],
                    registration=ref.registration,
                    exterior=sweep.get("exterior", defaults.get("exterior")),
                    scene_mm_per_unit=sweep.get("voxelMm", defaults.get("voxelMm")),
                )
            pins = tuple(
                Pin(
                    asset_id=ref.asset,
                    revision_id=ref.revision,
                    export_id=ref.export,
                    requirement_id=f"part:{part}",
                    registration=ref.registration,
                    pose=ref.pose,
                    stage="replay",
                )
                for part, ref in exact_refs.items()
            )
            consumers.append(
                Consumer(
                    id=cid,
                    title=sweep.get("title", sweep["id"]),
                    kind="ultrasound-sweep",
                    owner_path=owner,
                    requirements=reqs,
                    pins=pins,
                )
            )
    return consumers


def _worked_consumers(repo: Path, registry: AssetRegistry | None) -> Iterable[Consumer]:
    """Preserved visit inputs for replay and Exams development, not shipped packs."""

    def refs(x: Any, owner: dict | None = None) -> Iterable[tuple[ExportRef, BytePin | None]]:
        if isinstance(x, dict):
            if {"asset", "revision", "export"} <= x.keys():
                ref = ExportRef(asset=x["asset"], revision=x["revision"], export=x["export"])
                yield ref, ref_byte_pin(owner or {}, ref.key)
            for child in x.values():
                yield from refs(child, x)
        elif isinstance(x, list):
            for child in x:
                yield from refs(child)

    for path in sorted((repo / "lessons/ultrasound-anatomy/visits").glob("*/visit.json")):
        registry = registry or AssetRegistry.load(repo)
        visit = _read_json(path)
        pins = []
        resolved = {ref: registry.require_export(ref, expected=pin) for ref, pin in refs(visit)}
        for ref, export in sorted(resolved.items(), key=lambda item: item[0].key):
            pins.append(
                Pin(
                    asset_id=ref.asset,
                    revision_id=ref.revision,
                    export_id=ref.export,
                    stage="replay",
                    sha256=export.pin.sha256,
                )
            )
        yield Consumer(
            id="visit:" + path.parent.name,
            title=visit["record"]["title"],
            owner_path=path.relative_to(repo).as_posix(),
            kind="ultrasound-case",
            pins=tuple(pins),
        )


ConsumerReader = Callable[[Path, AssetRegistry | None], Iterable[Consumer]]
READERS: tuple[ConsumerReader, ...] = (
    _study_consumers,
    _body_systems_consumers,
    bio_os_consumers,
    _respiratory_motion,
    portable_consumers,
    _gallery_consumers,
    _worked_consumers,
    guide_consumers,
)


def read_consumers(
    repo: Path,
    *,
    registry: AssetRegistry | None = None,
    readers: tuple[ConsumerReader, ...] = READERS,
) -> DeliveryGraph:
    root = repo.resolve()
    return DeliveryGraph(consumers=tuple(c for read in readers for c in read(root, registry)))
