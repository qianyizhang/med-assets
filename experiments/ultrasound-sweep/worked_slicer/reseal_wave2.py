"""Reseal scoped Worked geometry readers from a verified Gallery predecessor."""

import argparse
import json
import math
import re
import shutil
import struct
import subprocess
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from ultrasound_worked import freeze_playback

from assetkit.registry import AssetRegistry, ExportRef
from assetkit.ultrasound.compact import load_visit
from assetkit.ultrasound.poses import prepare_pose_exports
from assetkit.ultrasound.receipts import (
    COMBINED_DECISION,
    discovery_inputs,
    identity,
    read,
    worked_inputs,
)
from assetkit.ultrasound.schema import visit_data
from assetkit.ultrasound.visits import VISITS
from med_assets.artifacts import repo_file, source_path, unique_keys, verify_payload
from med_assets.ultrasound import load_catalog

from .overlay import REPO
from .portable import materialize_player
from .reseal_ct import RECORD

GEOMETRY_KEYS = ("bytes", "file", "meshToVoxel", "pose", "sha256")
CHAPTER_BINDINGS = ("parts", "requiredParts")
DISCOVERY_RECEIPT = "experiments/ultrasound-sweep/gallery-discovery/receipt.json"
RESEALER = "experiments/ultrasound-sweep/worked_slicer/reseal_wave2.py"
PREGNANCY_PREDECESSOR = "90e3c5819858638db41cd349016cd5cd779aa51c"
PREGNANCY_MANIFEST_SHA256 = "aa5b5b36c2d731cc5947d6fd9a6707a3db2d726d3ff5bfc1490cacb5f9f253b8"
PREGNANCY_RECEIPT_SHA256 = "8c60f8c6e3be584476e7ef5b3874f13e9376fc0eb4248b0eef96cab759d302f1"
PREDECESSOR_RESEALER_SHA256 = "244d01d16bb18ce20e2ebd50c8238559be741bf4c36745dc13fe6c3d4cec4a20"
PLACEMENT_EDITS = {
    **{f"pregnancy-early-{kind}": {"right-ovary", "right-follicles"}
       for kind in ("normal", "limited", "abnormal")},
    "pregnancy-first-abnormal": {"heart-interface", "stomach"},
    "pregnancy-first-limited": {"cardiac-region", "stomach"},
}
PLACEMENT_LIMIT_MM = 0.0001


def predecessor_file(repo, revision, path, pins):
    raw = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=repo)
    if sha256(raw).hexdigest() != pins[path]:
        raise ValueError(f"Predecessor source does not match the Worked receipt: {path}")
    return json.loads(raw, object_pairs_hook=unique_keys)


def declaration_path(visit):
    return f"{VISITS}/{visit}/visit.json"


def verify_selected_declaration(before, after, old_files, new_files, selected):
    for declaration in (before, after):
        declaration.pop("record")
        verification = declaration["verification"]
        replay = verification.pop("referenceReplaySha256", None)
        if replay is not None and not re.fullmatch(r"[a-f0-9]{64}", replay):
            raise ValueError("Expected the exact verification replay SHA-256")
    file_edits = {
        old_files[part]: new_files[part] for part in selected & old_files.keys() & new_files.keys()
    }
    for missing in before["verification"].get("missingMesh", ()):
        if missing.get("mesh") in file_edits:
            missing["mesh"] = file_edits[missing["mesh"]]
    if before != after:
        raise ValueError("Selected alteration changes nongeometry Worked declaration metadata")


def verify_reseal_inputs(repo, receipt, revision, edits, discovery_tracks, placement=False):
    decision_path = receipt["closeoutDecision"]
    if decision_path != COMBINED_DECISION:
        raise ValueError("Use the combined canonical Worked decision for a Wave 2 reseal")
    old_pins = receipt["inputs"]
    new_pins = worked_inputs(repo, decision=decision_path)
    visit_paths = {declaration_path(visit) for visit in edits}
    expected = visit_paths | {decision_path}
    if discovery_tracks:
        expected.add(DISCOVERY_RECEIPT)
    if RESEALER not in old_pins or placement:
        expected.add(RESEALER)
    changed = {
        path
        for path in old_pins.keys() | new_pins.keys()
        if old_pins.get(path) != new_pins.get(path)
    }
    if changed != expected:
        raise ValueError(f"Unexpected Worked receipt input changes: {sorted(changed ^ expected)}")

    previous = predecessor_file(repo, revision, decision_path, old_pins)
    current = read(repo_file(repo, decision_path))
    for visit in edits:
        pin = new_pins[declaration_path(visit)]
        if visit in previous["compactedPredecessorVisitSha256"]:
            previous["compactedPredecessorVisitSha256"][visit] = pin
        else:
            previous["visits"][visit]["authoringSha256"] = pin
    if RESEALER not in old_pins:
        previous["recipeInputs"].append(RESEALER)
    if previous != current:
        raise ValueError("Worked decision changes an issued approval or an unselected input pin")

    if discovery_tracks:
        before = predecessor_file(repo, revision, DISCOVERY_RECEIPT, old_pins)
        after = read(repo_file(repo, DISCOVERY_RECEIPT))
        a, b = before["inputs"], after["inputs"]
        track_changes = {path for path in a.keys() | b.keys() if a.get(path) != b.get(path)}
        if (
            before.keys() != after.keys()
            or track_changes != discovery_tracks
            or any(before[key] != after[key] for key in before.keys() - {"catalog", "inputs"})
        ):
            raise ValueError(
                "Discovery receipt changes an unselected input or a frozen playback pack"
            )
    return old_pins, new_pins


def read_page(worked, visit):
    relative = Path(visit["route"]).with_suffix("")
    page = repo_file(worked, f"{relative}-sweep.html")
    prefix, content = page.read_text().split(RECORD)
    embedded, suffix = content.split("</script>", 1)
    record = json.loads(embedded)
    if record["id"] != visit["id"]:
        raise ValueError(f"Wrong embedded visit in {page}")
    return page, prefix, record, suffix


def normalized(binding):
    result = dict(binding)
    result["ref"] = {key: value for key, value in binding["ref"].items() if key != "record"}
    return result


def media_root(worked, owner, record):
    local = source_path(record["workedSlicer"]["mediaRoot"].rstrip("/"))
    return worked / "cases" / source_path(owner) / local


def geometry_parts(record):
    parts = record["workedSlicer"]["parts"]
    return {
        part["id"]: {
            key: value for key, value in normalized(part).items() if key in (*GEOMETRY_KEYS, "ref")
        }
        for part in parts
    }


def compare_chapters(old, new, changed):
    if len(old) != len(new):
        raise ValueError("Worked chapter count changed")
    result = []
    for before, after in zip(old, new, strict=True):
        edit = dict(before)
        for key in CHAPTER_BINDINGS:
            previous, current = before.get(key), after.get(key)
            if previous is None and current is None:
                continue
            if previous is None or current is None:
                raise ValueError(f"Worked chapter binding shape changed: {before['id']}/{key}")
            if [part for part in previous if part not in changed] != [
                part for part in current if part not in changed
            ]:
                raise ValueError(f"Unselected chapter bindings changed: {before['id']}/{key}")
            edit[key] = current
        if edit != after:
            raise ValueError(f"Worked acquisition or chapter content changed: {before['id']}")
        result.append(edit)
    return result


def packed_mesh(path):
    raw = path.read_bytes()
    if len(raw) < 8:
        raise ValueError(f"Incomplete packed mesh: {path}")
    vertices, faces = struct.unpack_from("<2I", raw)
    split = 8 + 12 * vertices
    if not vertices or not faces or len(raw) != split + 12 * faces:
        raise ValueError(f"Invalid packed mesh size: {path}")
    data = memoryview(raw)
    return vertices, faces, data[8:split], data[split:]


def oriented_faces(data, vertices):
    faces = []
    for a, b, c in struct.iter_unpack("<3I", data):
        if max(a, b, c) >= vertices or len({a, b, c}) != 3:
            raise ValueError("Invalid packed face indices")
        faces.append(min((a, b, c), (b, c, a), (c, a, b)))
    return sorted(faces)


def verify_placement(old_mesh, new_mesh, before, after, coordinates, registry):
    part_id = before["id"]
    if (
        after["file"] != before["file"]
        or "meshToVoxel" in before
        or "pose" in before
        or "pose" in after
        or "meshToVoxel" not in after
    ):
        raise ValueError(f"Expected a placed donor at the unchanged Worked alias: {part_id}")
    old_ref = ExportRef.from_json(normalized(before)["ref"], context=part_id)
    donor_ref = ExportRef.from_json(normalized(after)["ref"], context=part_id)
    if part_id.startswith("right-"):
        donor = old_ref.model_copy(update={"export": part_id.replace("right-", "left-", 1)})
    else:
        donor = ExportRef(asset="anatomy:authored:pregnancy-first-normal-worked", revision="r01",
                          export="stomach" if part_id == "stomach" else "model-heart")
    if donor != donor_ref:
        raise ValueError(f"Unexpected placement donor: {part_id}")

    frame = registry.require_export(donor_ref).frame
    voxel_mm = coordinates["voxelMm"]
    if (
        frame is None
        or frame.convention != "authored-sweep"
        or frame.millimetres_per_unit != voxel_mm
        or any(row[:3] != [voxel_mm if i == j else 0 for j in range(3)]
               for i, row in enumerate(coordinates["rasMmFromVoxel"][:3]))
    ):
        raise ValueError(f"Expected matching authored RAS scene units: {part_id}")
    matrix = after["meshToVoxel"]
    rows = [row[:3] for row in matrix[:3]]
    a, b, c = rows
    determinant = sum(a[i] * (b[i - 2] * c[i - 1] - b[i - 1] * c[i - 2]) for i in range(3))
    if not math.isclose(determinant, 1, rel_tol=0, abs_tol=1e-6):
        raise ValueError(f"Worked placement must preserve physical size and handedness: {part_id}")

    old_v, old_f, old_points, old_faces = packed_mesh(old_mesh)
    new_v, new_f, new_points, new_faces = packed_mesh(new_mesh)
    if (old_v, old_f) != (new_v, new_f) or oriented_faces(old_faces, old_v) != oriented_faces(new_faces, new_v):
        raise ValueError(f"Worked placement changes indexed topology or winding: {part_id}")
    for old, new in zip(struct.iter_unpack("<3f", old_points), struct.iter_unpack("<3f", new_points), strict=True):
        placed = [sum(row[i] * new[i] for i in range(3)) + row[3] for row in matrix[:3]]
        distance = math.dist(old, placed) * voxel_mm
        if not math.isfinite(distance) or distance > PLACEMENT_LIMIT_MM:
            raise ValueError(f"Worked placement misses the frozen surface by {distance:.6g} mm: {part_id}")


def retarget(repo, worked, visit, declaration, prior_declaration, registry, selected, *, placement):
    page, prefix, old, suffix = read_page(worked, visit)
    expected, files = visit_data(declaration, registry)
    before, after = old["workedSlicer"], expected["workedSlicer"]
    base_rows = {part["id"]: part for part in before["parts"]}
    rows = {part["id"]: part for part in after["parts"]}
    changed = {
        part
        for part in base_rows.keys() | rows.keys()
        if part not in base_rows
        or part not in rows
        or normalized(base_rows[part]) != normalized(rows[part])
    }
    if changed != selected:
        raise ValueError(
            f"Unplanned binding set for {visit['id']}: expected {sorted(selected)}, found {sorted(changed)}"
        )
    if placement and (base_rows.keys() != rows.keys() or before["chapters"] != after["chapters"]):
        raise ValueError(f"Worked placement changes chapter or part IDs: {visit['id']}")
    verify_selected_declaration(
        prior_declaration,
        read(repo_file(repo, declaration_path(visit["id"]))),
        {part: row["file"] for part, row in base_rows.items()},
        {part: row["file"] for part, row in rows.items()},
        selected,
    )
    for part in base_rows.keys() & rows.keys() & changed:
        prev, new = normalized(base_rows[part]), normalized(rows[part])
        metadata = prev.keys() | new.keys()
        metadata -= set(GEOMETRY_KEYS) | {"ref"}
        if any(prev.get(key) != new.get(key) for key in metadata):
            raise ValueError(f"Nongeometry data changed for {visit['id']}/{part}")

    specimen = dict(before, parts=after["parts"], chapters=after["chapters"])
    if dict(old, workedSlicer=specimen) != expected:
        raise ValueError(f"Worked visit or acquisition metadata changed: {visit['id']}")
    before["chapters"] = compare_chapters(before["chapters"], after["chapters"], changed)
    before["parts"] = [
        part if part["id"] in changed else base_rows[part["id"]] for part in after["parts"]
    ]
    media = media_root(worked, declaration["owner"], old)
    retired = {
        repo_file(media, base_rows[part]["file"], exists=False): {
            key: base_rows[part][key] for key in ("bytes", "sha256")
        }
        for part in changed & base_rows.keys()
    }
    new_bindings = []
    for part in changed & rows.keys():
        row = rows[part]
        pin = {key: row[key] for key in ("bytes", "sha256")}
        mesh = verify_payload(files[part], dict(path=str(files[part]), **pin))
        target = repo_file(media, row["file"], exists=False)
        occupying = identity(target) if target.exists() else None
        if occupying is not None and occupying != pin and retired.get(target) != occupying:
            raise ValueError(f"Unexpected payload already occupies a Worked mesh path: {target}")
        if placement:
            if occupying != retired[target]:
                raise ValueError(f"Missing outgoing placed part: {target}")
            verify_placement(target, mesh, base_rows[part], row, after["coordinates"], registry)
        if occupying != pin:
            shutil.copyfile(mesh, target)
        new_bindings.append((mesh, pin))
    data = json.dumps(old, ensure_ascii=False).replace("<", r"\u003c")
    page.write_text(prefix + RECORD + data + "</script>" + suffix)
    return retired, new_bindings


def edited_parts(specs):
    visits = defaultdict(set)
    for item in specs:
        visit, part = source_path(item).split("/")
        visits[visit].add(part)
    return visits


def reseal(
    repo,
    release,
    manifest_sha256,
    portable,
    package,
    receipt_sha256,
    output,
    edits,
    revision,
    tracks,
):
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a fresh Worked-exam package directory")
    sweep = repo / "experiments/ultrasound-sweep"
    raw_receipt = repo_file(package, "receipt.json").read_bytes()
    if sha256(raw_receipt).hexdigest() != receipt_sha256:
        raise ValueError("Predecessor Worked receipt differs from its independent SHA-256")
    receipt = json.loads(raw_receipt)
    prior_revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
        cwd=repo,
        text=True,
    ).strip()
    placement = receipt["inputs"].get(RESEALER) == PREDECESSOR_RESEALER_SHA256
    if placement and (
        prior_revision != PREGNANCY_PREDECESSOR
        or manifest_sha256 != PREGNANCY_MANIFEST_SHA256
        or receipt_sha256 != PREGNANCY_RECEIPT_SHA256
        or edits != PLACEMENT_EDITS
        or tracks
    ):
        raise ValueError("The Slice 2C producer update requires the reviewed pregnancy placement scope")
    old_pins, new_pins = verify_reseal_inputs(repo, receipt, prior_revision, edits, tracks, placement)
    catalog = load_catalog(package, receipt)
    metadata = {
        key: catalog[key]
        for key in (
            "visits",
            "chapterMeshBindings",
            "registeredAcquisitions",
            "standaloneRoutes",
        )
    }
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    discovery_package = sweep / "gallery-discovery"
    discovery_receipt = read(discovery_package / "receipt.json")
    discovery = read(
        verify_payload(
            discovery_package / "catalog.json",
            dict(path="catalog.json", **discovery_receipt["catalog"]),
        )
    )
    if discovery_receipt["inputs"] != discovery_inputs(sweep):
        raise ValueError("Current Discovery catalog differs from its authored inputs")
    tours = discovery["tours"]
    current_digests = {digest for tour in tours for digest in tour["meshSha256"].values()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "predecessor"
        materialize_player(release, manifest_sha256, stage, portable=portable)
        player = stage / "ultrasound-player"
        worked = player / "worked"
        rows = {visit["id"]: visit for visit in metadata["visits"]}
        declarations = {}
        for visit in rows:
            path = repo / "lessons/ultrasound-anatomy/visits" / visit / "visit.json"
            if path.is_file():
                declarations[visit], _ = load_visit(path)
        retired = set()
        for visit, parts in edits.items():
            prior = predecessor_file(repo, prior_revision, declaration_path(visit), old_pins)
            removed, bindings = retarget(
                repo, worked, rows[visit], declarations[visit], prior, registry, parts,
                placement=placement,
            )
            retired.update(removed)
            for mesh, pin in bindings:
                if pin["sha256"] in current_digests:
                    target = player / "geometry" / (pin["sha256"] + ".mesh")
                    if target.exists():
                        verify_payload(target, dict(path=str(target), **pin))
                    else:
                        shutil.copyfile(mesh, target)
        active = set()
        for visit, declaration in declarations.items():
            _, _, record, _ = read_page(worked, rows[visit])
            if geometry_parts(record) != geometry_parts(declaration["record"]):
                raise ValueError(f"Worked geometry changed outside the selected edits: {visit}")
            media = media_root(worked, declaration["owner"], record)
            for part in record["workedSlicer"]["parts"]:
                target = repo_file(media, part["file"])
                pin = {key: part[key] for key in ("bytes", "sha256")}
                verify_payload(target, dict(path=part["file"], **pin))
                active.add(target)
        for path in retired - active:
            path.unlink()

        prepare_pose_exports(repo, registry, player, tours)
        shutil.copyfile(player / "pose-exports.json", worked / "pose-exports.json")
        for weights in (player / "geometry").glob("*.u8"):
            target = worked / "geometry" / weights.name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(weights, target)
        frozen = Path(temporary) / "worked-package"
        freeze_playback(
            repo, worked, player, frozen, metadata, decision=receipt["closeoutDecision"]
        )
        if read(frozen / "receipt.json")["inputs"] != new_pins:
            raise ValueError("Worked receipt inputs changed during the reseal")
        if output.exists() or output.is_symlink():
            raise ValueError("Output appeared while resealing the Worked package")
        frozen.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Directory containing the predecessor manifest")
    parser.add_argument("manifest_sha256", help="Independent exact predecessor manifest pin")
    parser.add_argument(
        "portable", type=Path, help="Assembled and verified predecessor ultrasound-player"
    )
    parser.add_argument("package", type=Path, help="Predecessor Worked receipt, catalog and shards")
    parser.add_argument("receipt_sha256", help="Independent exact predecessor Worked receipt pin")
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--predecessor-source", required=True, help="Exact predecessor Git revision"
    )
    parser.add_argument("--discovery-track", action="append", default=[], metavar="TRACK_PATH")
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--edit", action="append", required=True, metavar="VISIT/PART")
    args = parser.parse_args()
    reseal(
        args.repo.resolve(),
        args.release.resolve(),
        args.manifest_sha256,
        args.portable.resolve(),
        args.package.resolve(),
        args.receipt_sha256,
        args.output.resolve(),
        edited_parts(args.edit),
        args.predecessor_source,
        {source_path(track) for track in args.discovery_track},
    )
    print(f"Sealed {args.output.resolve()}")


if __name__ == "__main__":
    main()
