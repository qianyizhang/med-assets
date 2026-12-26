"""Stage exact, independently viewable anatomy for worked ultrasound chapters."""

import json
import re
from hashlib import sha256

from assetkit import AssetRegistry
from assetkit.blobs import read_verified
from assetkit.package_records import record_assets
from assetkit.registry import RecordExportRef
from med_assets.ultrasound.sweep import validate_mesh

from .issued_refs import ISSUED_OWNERS, ISSUED_PATHOLOGY_PARTS

# Paths inside the frozen playback package used to qualify a saved review.
RUNTIME = ("pathology/index.html", "pathology/companion.js", "pathology/companion.css", "scene.js")
VIEWS = {"oblique", "coronal", "axial", "superior", "sagittal"}


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError(f"Invalid pathology scene identifier: {value!r}")
    return value


def placement(export, subject):
    frame = export.frame
    if (
        export.voxel_grid is not None
        and export.voxel_grid.case == subject
        and frame
        and frame.convention == "voxel-index"
    ):
        return export.voxel_grid.ras_mm_from_voxel
    if (
        frame
        and frame.convention == "authored-sweep"
        and frame.case == subject
        and frame.sweep is None
    ):
        scale = frame.millimetres_per_unit
        return ((scale, 0, 0, 0), (0, scale, 0, 0), (0, 0, scale, 0), (0, 0, 0, 1))
    raise ValueError(f"Expected native pathology coordinates for {subject}: {export.id}")


def bind_pathology(repo, destination, evidence, consumer):
    case, chapter_id = map(identifier, (consumer["case"], consumer["chapter"]))
    where = f"{case}/{chapter_id}"
    if consumer["id"].removesuffix(":pathology") != f"ultrasound:case:{case}:{chapter_id}":
        raise ValueError(f"{where}: consumer identity must name the bound case and chapter")
    (chapter,) = [row for row in evidence[case] if row["id"] == chapter_id]
    if chapter["evidenceFrame"] != consumer["workedFrame"]:
        raise ValueError(f"{where}: pathology companion must use the reviewed worked frame")
    if "pathology" in chapter:
        raise ValueError(f"{where}: duplicate pathology companion")

    presentation = consumer["scene"]
    styles = presentation["parts"]
    requirements = {row["id"]: row for row in consumer["requirements"]}
    pins = consumer["pins"]
    expected = {f"part:{identifier(part)}" for part in styles}
    if (
        not expected
        or expected != requirements.keys()
        or expected != {pin["requirement"] for pin in pins}
        or len(pins) != len(expected)
        or len(consumer["requirements"]) != len(expected)
    ):
        raise ValueError(
            f"{where}: expected exactly one native pin and requirement per pathology part"
        )

    registry = AssetRegistry.load_records(repo, [pin["record"] for pin in pins])
    parts, payloads, subjects, sources, records = {}, {}, {}, {}, {}
    for pin in pins:
        requirement = requirements[pin["requirement"]]
        part = pin["requirement"].removeprefix("part:")
        ref = RecordExportRef.model_validate(
            {key: pin[key] for key in ("record", "asset", "revision", "export")}
        )
        _, _, export = registry.require_record_export(ref)
        subject = requirement["subject"]
        issued, source_subject, source_part = ref, subject, part
        if reused := ISSUED_PATHOLOGY_PARTS.get((case, part)):
            key, sha, native_subject, asset, revision = reused
            if ref.key == key and export.sha256 == sha:
                issued = RecordExportRef(
                    record=ISSUED_OWNERS[asset], asset=asset, revision=revision, export=part
                )
                source_subject, source_part = native_subject, export.id
        if (
            pin["registration"] != "native"
            or pin.get("transform") is not None
            or not export.sha256
            or not export.bytes
            or export.format != "mesh"
            or export.sha256 != pin["sha256"]
            or len(export.parts) != 1
            or export.parts[0].id != source_part
        ):
            raise ValueError(f"{where}: invalid governed pathology mesh pin for {part}")
        matrix = placement(export, source_subject)
        style = styles[part]
        label, color, opacity = style["label"], style["color"], style.get("opacity", 1)
        if (
            not isinstance(label, str)
            or not label.strip()
            or not isinstance(color, str)
            or not re.fullmatch(r"#[0-9a-fA-F]{6}", color)
            or type(opacity) not in (int, float)
            or not 0 < opacity <= 1
        ):
            raise ValueError(f"{where}: invalid pathology part style for {part}")
        path = f"pathology/meshes/{export.sha256}.mesh"
        raw = read_verified(repo, export.path, export.sha256, export.bytes)
        validate_mesh(raw, path)
        payloads[path] = raw
        parts[part] = dict(
            label=label,
            color=color,
            opacity=opacity,
            path=path,
            meshSha256=export.sha256,
            rasMmFromMesh=matrix,
            export=issued.model_dump(by_alias=True),
        )
        subjects[part] = subject
        if issued.record not in records:
            _, rows = record_assets(json.loads((repo / issued.record).read_text()), issued.record)
            records[issued.record] = {row["assetId"]: row for row in rows}
        revision = next(
            row
            for row in records[issued.record][issued.asset]["revisions"]
            if row["revisionId"] == issued.revision
        )
        sources[part] = revision["sourceIds"]

    states = {}
    used = set()
    for state in presentation["states"]:
        state_id = identifier(state["id"])
        members = state["parts"]
        if (
            state_id in states
            or not members
            or len(members) != len(set(members))
            or not set(members) <= parts.keys()
            or len({subjects[member] for member in members}) != 1
            or not isinstance(state["label"], str)
            or not state["label"].strip()
        ):
            raise ValueError(f"{where}: invalid or mixed-subject pathology state {state_id}")
        states[state_id] = dict(id=state_id, label=state["label"], parts=members)
        used.update(members)
    initial = presentation["initialState"]
    if used != parts.keys() or initial not in states or len(set(subjects.values())) != 1:
        raise ValueError(
            f"{where}: pathology states must cover all parts in one subject and declare an initial state"
        )

    view = presentation.get("initialView", "oblique")
    if view not in VIEWS:
        raise ValueError(f"{where}: unknown pathology view {view!r}")
    focus = presentation.get("focusPart")
    if focus is not None and focus not in states[initial]["parts"]:
        raise ValueError(f"{where}: focus must be a part of the initial pathology state")
    scene = dict(
        case=case,
        chapter=chapter_id,
        frame=chapter["evidenceFrame"],
        title=consumer["title"],
        observation=consumer["observation"],
        initialState=initial,
        initialView=view,
        states=list(states.values()),
        parts=parts,
    )
    if focus:
        scene["focusPart"] = focus
    raw = (
        json.dumps(scene, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    ).encode()
    scene_sha = sha256(raw).hexdigest()
    scene_path = f"pathology/scenes/{scene_sha}.json"
    for path, payload in {**payloads, scene_path: raw}.items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    chapter["pathology"] = dict(
        sceneSha256=scene_sha,
        observation=scene["observation"],
        parts=parts,
        states=scene["states"],
        initialState=initial,
        sourceIds=sources,
    )
    review_meshes = chapter.setdefault("reviewMeshes", {})
    for part, mesh in parts.items():
        if part in review_meshes:
            raise ValueError(f"{where}: duplicate reviewed part {part}")
        review_meshes[part] = dict(
            path=mesh["path"],
            placement={"pathology": scene_sha},
            inputs=[scene_path, *RUNTIME, *(path for path in payloads if path != mesh["path"])],
        )
