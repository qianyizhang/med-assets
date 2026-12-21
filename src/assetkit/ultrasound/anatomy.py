"""Resolve landmark requirements for modeled acquisitions and index their named exports."""

from collections import defaultdict
from pathlib import Path
from typing import Any

from assetkit.registry import AssetRegistry, BytePin, ExportRef
from assetkit.ultrasound.compact import load_visit
from med_assets.ultrasound.modeled_acquisition import modeled_acquisition
from med_assets.ultrasound.protocol_specs import LESSON, ProtocolSpecs

type Row = dict[str, Any]

# Named package parts, independent of which local alias a visit uses.
NECK = {
    (asset, part): (concept, side)
    for side in ("left", "right")
    for asset, part, concept in (
        ("anatomy:z-anatomy:duplex-arteries", f"{side}-cca", "common-carotid"),
        (
            f"anatomy:s1127:carotid-{side}",
            "carotid-right" if side == "right" else "common-carotid-artery-left",
            "common-carotid",
        ),
        (
            f"anatomy:s1127:internal-jugular-{side}",
            f"internal-jugular-vein-{side}",
            "internal-jugular",
        ),
        ("anatomy:z-anatomy:duplex-neck", f"{side}-jugular", "internal-jugular"),
    )
}
NECK["anatomy:authored:z-anatomy-right-jugular-volume", "right-jugular"] = (
    "internal-jugular",
    "right",
)
HEADS = {
    ("anatomy:authored:pregnancy-" + owner, part): owner.split("-")[0]
    for owner, part in [
        ("first-abnormal", "calvarium"),
        ("first-limited", "calvarium"),
        ("first-normal-worked", "calvarium"),
        ("mid", "calvarium"),
        ("late", "calvarium"),
        ("late-abnormal", "head"),
        ("late-limited-biometry", "head"),
        ("late-normal-worked", "head"),
        *(("mid-biometry-worked", case + "-head") for case in ("normal", "abnormal", "limited")),
    ]
}


def context(asset: str, part: str) -> tuple[str, str, str]:
    if (asset, part) in NECK:
        concept, side = NECK[asset, part]
        return concept, side, "adult"
    if (asset, part) in HEADS:
        return "calvarium", "", HEADS[asset, part]
    return "", "", ""


def indexed(rows: list[Row], owner: str) -> dict[str, Row]:
    by_id = {row["id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"Duplicate declaration in {owner}")
    return by_id


def anatomy(repo: Path, specs: ProtocolSpecs, regional: dict[str, Any] | None = None) -> Row:
    registry = AssetRegistry.load(repo)
    chapters = {}
    parts = {}
    coordinates = {}
    holds = {}
    for path in sorted((repo / LESSON / "visits").glob("*/visit.json")):
        visit, _ = load_visit(path)
        case = visit["record"]["id"]
        cfg = visit["record"]["workedSlicer"]
        if case in parts:
            raise ValueError(f"Repeated visit {case}")
        parts[case] = indexed(cfg["parts"], case)
        coordinates[case] = cfg["coordinates"]
        for key, entry in indexed(cfg["chapters"], case).items():
            chapters[f"{case}/{key}"] = entry
        for key, hold in visit.get("heldChapters", {}).items():
            holds[f"{case}/{key}"] = hold["reason"]
    routes = [route for view in specs.views.values() for route in view["governs"]]
    expected = chapters.keys() | holds.keys()
    if len(routes) != len(set(routes)) or set(routes) != expected or chapters.keys() & holds.keys():
        raise ValueError(
            f"Chapter inventory conflict. Missing {sorted(expected - set(routes))}, extra {sorted(set(routes) - expected)}"
        )
    exports: dict[str, Row] = {}
    by_pin = defaultdict(list)
    for a, v, e in registry.iter_exports():
        if e.sha256:
            by_pin[e.sha256].append((a.id, v.id, e.id))

    def resolve(ref: ExportRef, pin: BytePin) -> Row:
        if ref.key not in exports:
            resolved = registry.require_export(ref, expected=pin)
            info = registry.resolve_export(ref.asset, ref.revision, ref.export)
            assert info is not None
            asset, revision, export = info
            names = [part.id for part in resolved.parts]
            concept, side, stage = context(asset.id, names[0]) if len(names) == 1 else ("", "", "")
            exports[ref.key] = dict(
                asset=asset.id,
                revision=revision.id,
                variant=export.variant,
                export=export.id,
                package=asset.owner_dir,
                parts=names,
                selectors=[list(p.selectors) for p in resolved.parts],
                sha256=pin.sha256,
                bytes=pin.bytes,
                concept=concept,
                side=side,
                stage=stage,
                frame=resolved.frame.model_dump(exclude_none=True, mode="json")
                if resolved.frame
                else None,
                provenance=resolved.provenance.source,
            )
        result = exports[ref.key]
        if (result["sha256"], result["bytes"]) != (pin.sha256, pin.bytes):
            raise ValueError(f"Changed placement pin {ref.key}")
        return result

    requirements = []
    placements = {}
    uses = defaultdict(set)
    derived = []
    for view, row in specs.authored.items():
        if row["archetype"] != "endocavitary" and (
            not row["rubric"]
            or row["rubric"]["archetype"]
            != ("grayscale-bmode" if row["archetype"] == "direct-skin-bmode" else row["archetype"])
        ):
            raise ValueError(f"Conflicting acquisition class for {view}")
        for route in row["governs"]:
            if (route in holds) != (row["status"] == "held"):
                raise ValueError(f"Chapter status mismatch {route}")
            acquisition = modeled_acquisition(specs, view, route)
            sources = specs.landmark_sources(view, route)
            if set(sources) != set(row["landmarks"]):
                raise ValueError(f"Incomplete landmarks {view}")
            # Keep held and chart tasks in the inventory without inventing scan geometry.
            case = acquisition.case_id if acquisition else None
            chapter = chapters[acquisition.chapter_ref] if acquisition else {}
            active = set(chapter.get("parts", parts[case])) if case else set()
            for label, source in sources.items():
                names = source["parts"]
                if len(set(names)) != len(names):
                    raise ValueError(f"Duplicate placement {route}/{label}")
                entry: Row = dict(
                    view=view,
                    chapter=route,
                    landmark=label,
                    kind=source["kind"],
                    limit=source.get("limit", ""),
                    placements=[],
                    missing=[],
                    incompatible=[],
                )
                requirements.append(entry)
                if case is None:
                    kind = "held" if route in holds else "chart"
                    if source["kind"] != kind or names:
                        raise ValueError(f"Invalid {kind} landmark source for {route}")
                    continue
                if source["kind"] in {"held", "chart"}:
                    raise ValueError(f"Invalid scan landmark source for {route}")
                for local in names:
                    if local not in active or local not in parts[case]:
                        entry["missing"].append(local)
                        continue
                    part = parts[case][local]
                    ref = ExportRef.model_validate(part["ref"])
                    export = resolve(ref, BytePin(part["sha256"], part["bytes"]))
                    placement = route + "/" + local
                    if placement not in placements:
                        placements[placement] = dict(
                            export=ref.key,
                            local=local,
                            displayOnly=part["displayOnly"],
                            coordinates=coordinates[case],
                            meshToVoxel=part.get("meshToVoxel"),
                            pose=part.get("pose"),
                            frame=chapter["evidenceFrame"],
                        )
                    entry["placements"].append(placement)
                    targets = set(chapter.get("requiredParts", [])) | set(
                        chapter.get("pose", {}).get("expectedSectionParts", [])
                    )
                    # A compound context requirement may have no explicit section target
                    # for its supporting vessels. Use the side of the required node.
                    sides = {
                        token
                        for target in targets
                        for token in target.split("-")
                        if token in {"left", "right"}
                    }
                    opposite = any(
                        local.replace(side, other) in targets and side in local.split("-")
                        for side, other in (("left", "right"), ("right", "left"))
                    )
                    if (
                        (export["side"] and len(sides) == 1 and export["side"] not in sides)
                        or (local not in targets and opposite)
                        or export["side"]
                        and export["side"] not in local.split("-")
                        or (
                            export["stage"] in {"first", "mid", "late"}
                            and not case.startswith("pregnancy-" + export["stage"] + "-")
                        )
                        or (source["kind"] == "part" and part["displayOnly"])
                    ):
                        entry["incompatible"].append(local)
                    uses[ref.key].add(view)
            if case is None:
                continue
            for name, part in parts[case].items():
                if name in active and part["displayOnly"]:
                    ref = ExportRef.model_validate(part["ref"])
                    if (ref.asset, ref.export) in NECK:
                        resolve(ref, BytePin(part["sha256"], part["bytes"]))
                        uses[ref.key].add(view)
                        derived.append(
                            dict(
                                view=view,
                                chapter=route,
                                role="display",
                                local=name,
                                export=ref.key,
                                sha256=part["sha256"],
                            )
                        )
        preset = (regional or {}).get(view)
        if preset:
            representative = modeled_acquisition(specs, view)
            for name, pin in preset["registration"]["regionalSourceParts"].items():
                matches = by_pin[pin]
                key = ""
                if len(matches) == 1:
                    aid, revision_id, export_id = matches[0]
                    ref = ExportRef(asset=aid, revision=revision_id, export=export_id)
                    bound = registry.require_export(ref)
                    resolve(ref, bound.pin)
                    key = ref.key
                    uses[key].add(view)
                derived.append(
                    dict(
                        view=view,
                        chapter=representative.chapter_ref
                        if representative
                        else row["representative"],
                        role="regional source" if representative else "regional control",
                        local=name,
                        export=key,
                        sha256=pin,
                        variant=preset.get("variantId"),
                        patch=preset.get("patchId"),
                        region=preset["regionId"],
                    )
                )
    return dict(
        requirements=requirements,
        placements=placements,
        exports=exports,
        holds=holds,
        derived=derived,
        uses={k: sorted(v) for k, v in uses.items()},
    )
