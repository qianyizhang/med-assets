"""Independently resection the bilateral axillary capsules and compare both wall endpoints."""
import argparse
import json
import os
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_breast import footprint_hits
from delivery import decode_mesh
from med_assets.mesh_topology import topology
from prepare_scenes import mesh_bytes
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from trimesh.proximity import closest_point_naive
from trimesh.remesh import subdivide
from verify_mesh_slicer import contour_error, endpoint_error, loop_segments, sampled_segments

from anatomy_pose import posed_vertices
from assetkit.registry import AssetRegistry, ExportRef
from assetkit.ultrasound.compact import load_visit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
STUDY = HERE.parents[2]
PACKAGE = REPO / "models/axillary_nodes_worked"
NATIVE_PACKAGE = REPO / "models/axilla_ultrasound"
ORIGINAL_CASES = STUDY / "cases/organs/cases.json"
SKIN = REPO / ".artifacts/breast-tour/source/3d-vh-f-skin.glb"
SEAL = "e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49"
FREEZE_SHA = "3cf8e7a4caf5b8d75a484f6ef52d2fd2caeb0f6b71f9791f8e328a62b4438191"
BATCH_PATH = "axilla/final/axilla-reference.json"
LIMIT_MM = 0.5
VOXEL_MM = 1.5
SAVED = 12
STEP_MM = 0.02
OWNER = "anatomy:authored:axillary-worked"
NATIVE = "anatomy:authored:axilla-ultrasound"
TORSO_SHA = "cc5312ccdaee5bae3b8a78e271b7562eeeaa2e1a8f49f33a04eaa105188d8bce"
ORIGINAL_MEASUREMENTS = {
    "axillary-node-long": "Cortex 4.4 mm · Length 28 mm",
    "axillary-node-short": "Cortex 3.8 mm · Short axis 9.2 mm",
    "axillary-node-opposite": "Cortex 2.8 mm",
}
SETTINGS = {
    "axillary-node-long": {
        "side": "right", "axis": 0, "marks": [
            {"id": "right-cortex-long", "part": "right-capsule", "innerPart": "right-hilum",
             "axis": "depth", "atMm": 3.5, "label": "Cortex"},
            {"id": "right-length", "part": "right-capsule", "axis": "width", "atMm": 17.064, "label": "Length"},
        ],
        "text": "Identify the focal thick anterior cortex and retained, posteriorly displaced hilum. The cortical caliper spans the anterior capsule and hilar boundary.",
    },
    "axillary-node-short": {
        "side": "right", "axis": 1, "marks": [
            {"id": "right-cortex-short", "part": "right-capsule", "innerPart": "right-hilum",
             "axis": "depth", "atMm": 0.2, "label": "Cortex"},
            {"id": "right-short-axis", "part": "right-capsule", "axis": "depth", "atMm": 1.15,
             "label": "Short axis"},
        ],
        "text": "Rotate through the same right axillary node. Compare the focal anterior thickening with the thinner posterior cortex and identify the retained echogenic hilum.",
    },
    "axillary-node-opposite": {
        "side": "left", "axis": 0, "marks": [
            {"id": "left-cortex-long", "part": "left-capsule", "innerPart": "left-hilum",
             "axis": "depth", "atMm": 2.27, "label": "Cortex"},
        ],
        "text": "Compare the thin left cortex and preserved bright fatty hilum at the separately seated left level I window.",
    },
}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def pinned_geometry(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Mesh bytes differ from their pin: {path}")
    v, f = decode_mesh(raw, str(path))
    return v.astype(float), f


def geometry_row(registry, id_, asset, revision, export, label, color, tissue, opacity):
    ref = ExportRef(asset=asset, revision=revision, export=export)
    resolved = registry.require_export(ref)
    if resolved.local_path is None:
        raise ValueError(f"Worked replay requires a local mesh for {ref.key}")
    port = resolved.pin
    part = dict(
        id=id_, label=label, ref=ref.model_dump(), file=f"worked-axilla-{id_}.mesh", sha256=port.sha256,
        bytes=port.bytes, color=color, opacity=opacity, tissue=tissue, displayOnly=tissue is None,
    )
    return part, resolved.local_path


def part_rows():
    native = "models/axilla_ultrasound/asset.record.json"
    variant = "models/axillary_nodes_worked/asset.record.json"
    shared = "models/breast_ultrasound/asset.record.json"
    registry = AssetRegistry.load_records(REPO, [native, variant, shared])
    variants = []
    for side in ("right", "left"):
        for kind, color, tissue, opacity in (
            ("capsule", "#65969a", "cortex", 0.48), ("hilum", "#ecce82", "hilum", 1),
        ):
            id_ = f"{side}-{kind}"
            name = "node cortex exterior" if kind == "capsule" else "fatty hilum"
            variants.append(geometry_row(registry, id_, OWNER, "r01", id_,
                                         f"{side.title()} {name}", color, tissue, opacity))
    context = [
        geometry_row(registry, "torso", "anatomy:authored:breast-ultrasound", "torso-shared-r01", "torso",
                     "Fitted HRA axillary exterior", "#cc926f", None, 0.32),
        geometry_row(registry, "right-vessel", NATIVE, "vessels-r01", "axillary-vein",
                     "Right axillary vein · orientation", "#528eca", None, 0.75),
    ]
    context[0][0]["pose"] = "axilla-arm-abduction-r01"
    if context[0][0]["sha256"] != TORSO_SHA:
        raise ValueError("The governed fit needs the original native torso")
    return variants + context


def seeded_pose(landmark, axis, torso, saved_contact=None):
    c = np.asarray(landmark["contact"])
    basis = np.asarray(landmark["basis"])
    width, beam = basis[:, axis], basis[:, 2]
    pose = dict(
        contact=c.tolist(), width=width.tolist(), beam=beam.tolist(),
        fieldWidthMm=40, fieldDepthMm=34, probeWidthMm=32,
    )
    if saved_contact is not None:
        # Measure the displayed exterior at the issued acquisition plane.
        pose["contact"] = saved_contact
    residual = footprint_hits(torso, pose, np.linspace(-16, 16, 33), np.linspace(-4, 4, 9))
    if saved_contact is None:
        center = residual[4, 16]
        pose["contact"] = (c + center / VOXEL_MM * beam).round(9).tolist()
        residual = residual - center
    if np.max(np.abs(residual)) > 2.5:
        raise ValueError("Fitted exterior misses the closed probe footprint bound")
    return pose, [round(float(residual.min()), 5), round(float(residual.max()), 5)]


def plane_segments(mesh, pose):
    c, w, b = (np.asarray(pose[key]) for key in ("contact", "width", "beam"))
    segments = mesh_plane(mesh, np.cross(w, b), c)
    profile = VOXEL_MM * np.einsum("...j,kj->...k", segments - c, np.stack((w, b)))
    if np.any(np.abs(profile[..., 0]) >= pose["fieldWidthMm"] / 2) or np.any(
        (profile[..., 1] <= 0) | (profile[..., 1] >= pose["fieldDepthMm"])
    ):
        raise ValueError("Saved axillary contour intersects the calibrated crop")
    return profile


def crossings(segments, axis, at):
    mask = (segments[:, 0, 1-axis] < at) != (segments[:, 1, 1-axis] < at)
    a, b = segments[mask].transpose(1, 0, 2)
    t = (at - a[:, 1-axis]) / (b[:, 1-axis] - a[:, 1-axis])
    return np.sort(a[:, axis] + t * (b[:, axis] - a[:, axis]))


def endpoints(profiles, mark):
    axis = 0 if mark["axis"] == "width" else 1
    location = mark["atMm"]
    outer = crossings(profiles[mark["part"]], axis, location)
    if len(outer) != 2:
        raise ValueError(f"Calibration line must cross two outer boundaries: {mark['id']}")
    start, end = outer
    if inner := mark.get("innerPart"):
        inside = crossings(profiles[inner], axis, location)
        if not (len(inside) == 2 and start < inside[0] < inside[1] < end):
            raise ValueError(f"Retained hilum must be enclosed on the line: {mark['id']}")
        end = inside[0]
    return [[float(start), location], [float(end), location]] if axis == 0 else [
        [location, float(start)], [location, float(end)],
    ]


def winding(outer, points):
    t = outer.triangles[None] - points[:, None, None, :]
    a, b, c = np.moveaxis(t, 2, 0)
    na, nb, nc = (np.linalg.norm(v, axis=-1) for v in (a, b, c))
    ap, bp, cp = (np.einsum("...i,...i->...", v, w) for v, w in ((a, b), (b, c), (c, a)))
    denominator = na * nb * nc + ap * nc + bp * na + cp * nb
    numerator = np.einsum("...i,...i->...", a, np.cross(b, c))
    return np.abs(np.arctan2(numerator, denominator).sum(axis=1) / (2 * np.pi)) > 0.5


def nesting_proof(outer, inner, divisions):
    for mesh in (outer, inner):
        verified = topology(mesh.vertices * VOXEL_MM, mesh.faces)
        if (verified["components"] != 1 or verified["euler"] != 2 or verified["signedVolumeMm3"] <= 0
                or any(verified[key] for key in ("openEdges", "nonmanifoldEdges", "misorientedSharedEdges",
                                                 "degenerateTriangles", "intersectingNonincidentPairs"))):
            raise ValueError("Expected one outward watertight shell per structure")
    v, f = inner.vertices, inner.faces
    for _ in range(divisions):
        v, f = subdivide(v, f)
    nearest_vertex_bound = float(np.linalg.norm(v[f] - v[f[:, [1, 2, 0]]], axis=-1).max() / np.sqrt(3))
    clearance = np.inf
    for points in np.array_split(v, max(1, len(v) // 48)):
        if not winding(outer, points).all():
            raise ValueError("Hilum intersects or leaves its enclosing capsule")
        clearance = min(clearance, closest_point_naive(outer, points)[1].min())
    if clearance <= nearest_vertex_bound:
        raise ValueError("A complete inner surface needs positive clearance throughout every face")
    return dict(samples=len(v), minimumClearanceMm=round(float(clearance * VOXEL_MM), 6),
                coverageRadiusBoundMm=round(nearest_vertex_bound * VOXEL_MM, 6),
                conservativeClearanceMm=round(float((clearance-nearest_vertex_bound) * VOXEL_MM), 6),
                exteriorTriangles=len(outer.faces), hilumTriangles=len(inner.faces))


def source_inputs(frozen_path):
    if sha256(frozen_path.read_bytes()).hexdigest() != FREEZE_SHA:
        raise ValueError("Common HRA freeze differs from the independent pin")
    freeze = json.loads(frozen_path.read_bytes())
    recipe = runpy.run_path(str(PACKAGE / "rebuild.py"))
    fitted, landmarks = recipe["fit"](Path(os.environ.get("HRA_SKIN", SKIN)))
    rows = part_rows()
    registry = AssetRegistry.discover(REPO)
    payloads = {}
    for part, path in rows:
        id_ = part["id"]
        if id_ in fitted and mesh_bytes(*fitted[id_]) != path.read_bytes():
            raise ValueError(f"Governed fit did not reproduce exactly: {id_}")
        vertices, faces = pinned_geometry(path, part["sha256"])
        payloads[id_] = posed_vertices(registry, part, vertices), faces
    return freeze, landmarks, rows, payloads


def plan(landmarks, payloads, saved_contacts=None):
    meshes = {key: Trimesh(vertices=v, faces=f, process=False) for key, (v, f) in payloads.items()}
    proof = {
        side: nesting_proof(meshes[f"{side}-capsule"], meshes[f"{side}-hilum"], 2 if side == "right" else 3)
        for side in ("right", "left")
    }
    reference = dict(nesting=proof, chapters={})
    for id_, settings in SETTINGS.items():
        side = settings["side"]
        identifiers = [f"{side}-capsule", f"{side}-hilum"]
        saved = saved_contacts[id_] if saved_contacts is not None else None
        pose, contact = seeded_pose(landmarks[side], settings["axis"], payloads["torso"], saved)
        profiles = {key: plane_segments(meshes[key], pose) for key in identifiers}
        calipers = {mark["id"]: endpoints(profiles, mark) for mark in settings["marks"]}
        center = float(calipers[settings["marks"][0]["id"]][0][0])
        scan_wall = settings["marks"][0]
        outer = profiles[identifiers[0]]
        front_angle = float(np.degrees(np.arctan(abs(
            (crossings(outer, 1, center + 0.02)[0] - crossings(outer, 1, center - 0.02)[0]) / 0.04
        ))))
        if front_angle > 15:
            raise ValueError("A focal cortex mark needs a near-perpendicular depth line")
        outer_at_mark = crossings(outer, 1, scan_wall["atMm"])
        inner_at_mark = crossings(profiles[identifiers[1]], 1, scan_wall["atMm"])
        anterior, posterior = inner_at_mark[0] - outer_at_mark[0], outer_at_mark[-1] - inner_at_mark[-1]
        if (side == "right" and (anterior <= 4.2 or anterior <= 2 * posterior)) or (
            side == "left" and anterior >= 3.0
        ):
            raise ValueError("The two modeled node tasks need visibly different cortical morphology")
        for offset in (-SAVED * STEP_MM, SAVED * STEP_MM):
            axis = np.cross(pose["width"], pose["beam"])
            shifted = {**pose, "contact": (np.asarray(pose["contact"]) + axis * offset / VOXEL_MM).tolist()}
            if any(not len(plane_segments(meshes[key], shifted)) for key in identifiers):
                raise ValueError("The saved scrub guard loses the retained hilum")
        reference["chapters"][id_] = dict(
            pose=pose, contactResidualMm=contact, parts=identifiers, marks=settings["marks"],
            contours={key: values.tolist() for key, values in profiles.items()}, endpoints=calipers,
            anteriorCortexMm=float(anterior), posteriorCortexMm=float(posterior),
            hilumOffsetTowardDepthMm=float(np.mean(inner_at_mark) - np.mean(outer_at_mark)),
            anteriorCaliperNormalDepartureDeg=front_angle,
        )
    return reference


def runtime_meshes(rows, reference):
    marks = {key for chapter in reference["chapters"].values() for key in chapter["parts"]}
    inputs = [dict(id=part["id"], path=str(path), sha256=part["sha256"]) for part, path in rows if part["id"] in marks]
    chapters = [dict(id=id_, pose=row["pose"], parts=row["parts"], marks=row["marks"])
                for id_, row in reference["chapters"].items()]
    request = dict(mmPerUnit=VOXEL_MM, meshes=inputs, chapters=chapters)
    return request


def run_gate(visit, frozen_path, reference_path, output):
    freeze, landmarks, rows, geometries = source_inputs(frozen_path)
    issued = reference_path.read_bytes()
    issued_pin = visit["evidence"]["axillaReference"]["sha256"]
    if sha256(issued).hexdigest() != issued_pin:
        raise ValueError("Independent axillary reference differs from its issued pin")
    replay_pin = visit["verification"].get("referenceReplaySha256")
    saved_contacts = None
    if replay_pin:
        saved_contacts = {key: row["pose"]["contact"] for key, row in json.loads(issued)["chapters"].items()}
    reference = plan(landmarks, geometries, saved_contacts)
    reference["freezeSha256"] = FREEZE_SHA
    reference["meshIdentities"] = {part["id"]: part["sha256"] for part, _ in rows}
    fresh = encoded(reference)
    if sha256(fresh).hexdigest() != (replay_pin or issued_pin):
        raise ValueError("Independent axillary reference did not match its pin")
    replay_path = output / "axilla-reference.json"
    if replay_path.resolve() != reference_path.resolve():
        replay_path.write_bytes(fresh)
    config = visit["record"]["workedSlicer"]
    if config["coordinates"] != freeze["coordinates"] or config["material"] != freeze["material"]:
        raise ValueError("The axillary visit must use the frozen HRA frame and background")
    if config["parts"] != [part for part, _ in rows]:
        raise ValueError("The selected axillary ports differ from the exact native replay")
    for chapter in config["chapters"]:
        reference_chapter = reference["chapters"][chapter["id"]]
        expected_parts = reference_chapter["parts"] + ["torso"]
        if chapter["id"] != "axillary-node-opposite":
            expected_parts.append("right-vessel")
        if (chapter["pose"] != reference_chapter["pose"] or chapter["marks"] != reference_chapter["marks"]
                or chapter["parts"] != expected_parts or chapter["stepMm"] != STEP_MM
                or chapter["evidenceFrame"] != SAVED or chapter["frames"] != 25):
            raise ValueError("A saved axillary pose, anatomy or caliper differs from the reference")
    request = output / "runtime-request.json"
    request.write_bytes(encoded(runtime_meshes(rows, reference)))
    raw = subprocess.check_output(["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(request)], cwd=REPO)
    runtime = json.loads(raw)
    checks = {}
    for key, native in reference["chapters"].items():
        engine = runtime[key]
        pose = native["pose"]
        contours = {}
        for part, segments in native["contours"].items():
            actual = engine["sections"][part]
            witness = contour_error(sampled_segments(np.asarray(segments), pose),
                                    sampled_segments(loop_segments(actual["loops"]), pose), LIMIT_MM)
            if not (witness["pass"] and witness["maxMm"] <= LIMIT_MM):
                raise ValueError(f"Failed authored contour gate: {key}/{part}")
            contours[part] = witness
        calipers = {}
        reading = []
        for mark in native["marks"]:
            name = mark["id"]
            measurement = endpoint_error(native["endpoints"][name], engine["calipers"][name], LIMIT_MM, pose)
            if not measurement["pass"]:
                raise ValueError(f"Both endpoints of {key}/{name} must meet the authored gate")
            calipers[name] = measurement
            reading.append(f'{mark["label"]} {engine["calipers"][name]["lengthMm"]:.1f} mm')
        declared = next(row for row in config["chapters"] if row["id"] == key)
        if declared["measurement"] != " · ".join(reading):
            raise ValueError(f"The displayed value must describe the registered cut: {key}")
        checks[key] = dict(contours=contours, calipers=calipers, savedText=declared["measurement"])
    (output / "runtime-cuts.json").write_bytes(raw)
    (output / "breast-accuracy.json").write_bytes(encoded({
        "pass": True, "limitMm": LIMIT_MM, "referenceSha256": sha256(fresh).hexdigest(),
        "chapters": checks, "nesting": reference["nesting"],
    }))
    return {"cuts": runtime}


def claim(path, location):
    raw = path.read_bytes()
    return dict(path=location, bundle="batch", sha256=sha256(raw).hexdigest(), bytes=len(raw))


def build(frozen_path, output):
    freeze, landmarks, rows, geometries = source_inputs(frozen_path)
    reference = plan(landmarks, geometries)
    reference["freezeSha256"] = FREEZE_SHA
    reference["meshIdentities"] = {part["id"]: part["sha256"] for part, _ in rows}
    (output / "axilla-reference.json").write_bytes(encoded(reference))
    original = next(row for row in json.loads(ORIGINAL_CASES.read_bytes()) if row["id"] == "breast-axillary-node")
    original["limitations"] = (
        "Fictional visit. The registered grayscale and overlay support the worked morphology comparison. "
        "The original schematic color-flow exercise supplies illustrative flow context. Etiology remains undetermined. "
        "The breast workup and clinical history are visit assumptions."
    )
    chapters = []
    for key, settings in SETTINGS.items():
        native = reference["chapters"][key]
        reading = " · ".join(f'{mark["label"]} {np.linalg.norm(np.subtract(*native["endpoints"][mark["id"]])):.1f} mm'
                             for mark in native["marks"])
        view = next(view for view in original["views"] if view["image"] == f"images/{key}.svg")
        view["measurement"] = reading
        view["caption"] = settings["text"]
        row = dict(
            id=key, title=view["title"], viewImage=view["image"], observation=settings["text"], measurement=reading,
            acquisition="runtime-slicer", frames=25, evidenceFrame=SAVED, stepMm=STEP_MM, pose=native["pose"],
            exceptions=[], marks=settings["marks"], parts=native["parts"] + ["torso"],
        )
        if settings["side"] == "right":
            row["parts"].append("right-vessel")
        if key == "axillary-node-long":
            row["exemplar"] = {
                "sweep": "axilla", "frame": 12, "part": "axillary_node", "referenceKind": "modeled",
                "subject": "hra-right-axilla-teaching",
                "observation": "This separate HRA reference shows the standalone thin-walled node, retained for gross capsule and hilar orientation.",
            }
        chapters.append(row)
    original["workedSlicer"] = {
        "coordinates": freeze["coordinates"], "material": freeze["material"], "mediaRoot": "hra-worked/",
        "runtimeSource": "runtime-hra-axilla", "parts": [part for part, _ in rows], "chapters": chapters,
        "reportSummary": {
            "requires": ["axillary-node-long", "axillary-node-short", "axillary-node-opposite"],
            "unavailable": "Registered cortex comparison unavailable while required anatomy is missing.",
        },
    }
    doc = {
        "version": 1, "owner": "organs", "familyTitle": "Breast and axilla", "standaloneSweep": "axilla",
        "baselineManifest": SEAL,
        "workedReceiptSha256": sha256((STUDY / "gallery-worked/receipt.json").read_bytes()).hexdigest(),
        "record": original, "media": {}, "approvedExceptions": {},
        "heldChapters": {
            "axillary-tail-diagnostic": {
                "reason": "Complete right upper-breast coverage through the axillary tail needs a traceable native medial-to-lateral pass and visible full posterior context. The original saved coverage exercise remains available.",
                "evidence": "experiments/ultrasound-sweep/worked_slicer/visits/breast-axillary-node/README.md",
            },
        },
        "evidence": {
            "freeze": claim(frozen_path, "common/frozen-hra.json"),
            "axillaReference": claim(output / "axilla-reference.json", BATCH_PATH),
        },
        "verification": {
            "breastReference": "axillaReference",
            "missingMesh": [{"mesh": "worked-axilla-right-hilum.mesh", "affected": "axillary-node-long",
                             "healthy": "axillary-node-opposite"}],
        },
    }
    (output / "visit.json").write_bytes(encoded(doc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--visit", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    if args.visit is None:
        build(args.freeze, args.output)
    else:
        run_gate(load_visit(args.visit)[0], args.freeze, args.reference, args.output)


if __name__ == "__main__":
    main()
