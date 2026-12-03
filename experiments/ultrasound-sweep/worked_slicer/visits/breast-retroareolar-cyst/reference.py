"""Independent geometric and acoustic sample reference for the two cyst cuts."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import os
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from breast_anatomy import AnteriorSurface
from verify_mesh_slicer import contour_error, endpoint_error, loop_segments, sampled_segments

from assetkit.registry import AssetRegistry, ExportRef

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
VISIT = "breast-retroareolar-cyst"
AUTHORED = "models/breast_cyst_hra"
CONTEXT = "models/breast_ultrasound"
BASE = "e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49"
FRAME_IDS = ("breast-cyst-radial", "breast-cyst-anti")
FREEZE_SHA = "3cf8e7a4caf5b8d75a484f6ef52d2fd2caeb0f6b71f9791f8e328a62b4438191"
PARTS = {
    "torso-focused": (CONTEXT, "torso-shared-r01", "torso", "torso-focused.mesh",
                      "HRA focused torso", "#c58e78", None, 0.32),
    "papilla": (CONTEXT, "r02", "nipple", "nipple-focused.mesh",
                "Left native papilla", "#dd9d97", "nipple", 0.65),
    "breast-fat": (CONTEXT, "fat-shared-r01", "breast-fat", "fat-focused.mesh",
                    "HRA breast envelope", "#d1a771", None, 0.2),
    "pectoral": (CONTEXT, "pectoralis-r01", "pectoralis", "pectoralis.mesh",
                 "Modeled pectoral plane", "#af575a", "muscle", 0.55),
    "simple-cyst": (AUTHORED, "r01", "simple-cyst", "cyst.mesh",
                    "Authored simple cyst", "#5eaad9", "simple-cyst", 0.78),
}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def pin(path, relative):
    raw = path.read_bytes()
    return {"path": relative, "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "bundle": "batch"}


def part_rows():
    records = [f"{owner}/asset.record.json" for owner in (CONTEXT, AUTHORED)]
    registry = AssetRegistry.load_records(REPO, records)
    rows, exports = [], {}
    for part, (owner, revision, export, file, label, color, tissue, opacity) in PARTS.items():
        record_path = f"{owner}/asset.record.json"
        asset = load_recipe_asset(REPO / record_path)["assetId"]
        reference = ExportRef(asset=asset, revision=revision, export=export)
        resolved = registry.require_export(reference)
        if resolved.local_path is None:
            raise ValueError(f"Worked replay requires a local mesh for {reference.key}")
        exports[part] = resolved.local_path.relative_to(REPO).as_posix()
        item = resolved.pin
        rows.append({"id": part, "label": label, "color": color, "opacity": opacity, "tissue": tissue,
                     "displayOnly": tissue is None, "file": file, "ref": reference.model_dump(), "sha256": item.sha256,
                     "bytes": item.bytes})
    return rows, exports


def freeze_data(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != FREEZE_SHA:
        raise ValueError("The HRA frame freeze differs from the pinned input")
    frozen = json.loads(raw)
    for key, source in (
        ("breastAtlas", REPO / frozen["breastAtlas"]["path"]),
        ("skin", Path(os.environ.get("HRA_SKIN", REPO / ".artifacts/breast-tour/source/3d-vh-f-skin.glb"))),
    ):
        if pin(source, source.name)["sha256"] != frozen[key]["sha256"]:
            raise ValueError(f"HRA source differs: {key}")
    return frozen


def ellipsoid_reference(pose, center, semi_axes):
    # Exact central plane through an authored ellipsoid. This calculation
    # never reads vertices or derives its reference dimensions from the mesh.
    axis, depth_axis = np.array(pose["width"]), np.array(pose["beam"])
    local_center = (center - np.array(pose["contact"])) * 1.5
    x, y = map(float, (local_center @ axis, local_center @ depth_axis))
    if abs(x) > 1e-7:
        raise ValueError("Saved cyst cut must pass down the centered axis")
    angles = np.linspace(0, 2 * np.pi, 1024, endpoint=False)
    return np.stack((semi_axes[0] * np.cos(angles), y + semi_axes[1] * np.sin(angles)), axis=-1), y


def marks_and_evidence(site, layout, depth):
    width_name = "Length" if site == "breast-cyst-radial" else "Width"
    half_width = 6.0 if width_name == "Length" else 5.0
    marks = [{"id": f"cyst-{width_name.lower()}", "part": "simple-cyst", "axis": "width",
              "atMm": depth, "label": width_name}]
    endpoints = {marks[0]["id"]: [[-half_width, depth], [half_width, depth]]}
    if width_name == "Length":
        marks.append({"id": "cyst-ap", "part": "simple-cyst", "axis": "depth", "atMm": 0, "label": "AP"})
        endpoints["cyst-ap"] = [[0, depth - 4], [0, depth + 4]]
    probe = {
        "pose": layout,
        "interiorSamples": [[x, depth + y] for x in (-2.5, -1.5, 1.5, 2.5)
                            for y in (-1.7, -1.1, 1.1, 1.7)],
        # Symmetric matched-depth cohorts suppress single-speckle variation.
        "posteriorSamples": [[side * x, depth + y] for x in (0.8, 1.6, 2.4, 3.2, 4.0)
                             for side in (-1, 1) for y in (6.0, 6.8, 7.6, 8.4, 9.2, 10.0)],
        "adjacentSamples": [[side * x, depth + y] for x in (7.8, 8.6, 9.4, 10.2, 11.0)
                             for side in (-1, 1) for y in (6.0, 6.8, 7.6, 8.4, 9.2, 10.0)],
        "maximumInteriorMedian": 12,
        "minimumPosteriorGain": 10,
    }
    return marks, endpoints, probe


def local_containment(recipe, center, axes):
    """Bound the analytic envelope between the independently sampled HRA surfaces."""
    fat = AnteriorSurface(*recipe["source_mesh"]("fat"))
    samples = np.linspace(-1, 1, 17)
    directions = np.array([[x, y, z] for x in samples for y in samples for z in samples
                           if 0.96 <= x*x + y*y + z*z <= 1.04])
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    coords = center + (directions * (recipe["SEMIAXES_MM"] / 1.5)) @ axes.T
    clearances = []
    for x, y, z in coords:
        extrema = fat.extrema(x, z)
        if extrema is None:
            raise ValueError("Cyst lies outside the sampled native left breast envelope")
        clearances.append(min(y - extrema[0], extrema[1] - y) * 1.5)
    if min(clearances) <= 1:
        raise ValueError("Cyst envelope touches the sampled anterior or posterior boundary")
    return {"samples": len(clearances), "minimumAnteriorPosteriorClearanceMm": min(clearances)}


def make_reference(visit, frozen, out):
    recipe = runpy.run_path(str(REPO / AUTHORED / "rebuild.py"))
    center, axes, setup = recipe["frames"]()
    rows, exports = part_rows()
    rebuilt = recipe["rebuild"](out / "mesh-replay")
    if rebuilt.read_bytes() != (REPO / exports["simple-cyst"]).read_bytes():
        raise ValueError("The governed cyst did not byte-match its fresh geometry replay")
    contained = local_containment(recipe, center, axes)
    case = next(case for case in json.loads((STUDY / "cases/organs/cases.json").read_bytes())
                if case["id"] == VISIT)
    chapters, expected, props = [], {}, {}
    for i, (id_, pose, radii) in enumerate(zip(FRAME_IDS, setup["pose"], [(6, 4), (5, 4)], strict=True)):
        contour, depth = ellipsoid_reference(pose, center, radii)
        marks, endpoints, probes = marks_and_evidence(id_, pose, depth)
        expected[id_] = {"contourMm": contour.tolist(), "endpointsMm": endpoints}
        props[id_] = probes
        view = case["views"][i]
        chapters.append({
            "id": id_, "title": view["title"], "viewImage": view["image"],
            "frames": recipe["FRAME_COUNT"], "evidenceFrame": recipe["SAVED_FRAME"],
            "observation": (
                "Follow the long axis of the left retroareolar cyst. Compare its dark center with the brighter band behind it."
                if i == 0 else
                "Cross the same left-sided cyst at right angles to record its width and inspect the posterior enhancement."
            ),
            "measurement": ("Length 12.0 mm · AP 8.0 mm" if i == 0 else "Width 10.0 mm"),
            "marks": marks, "pose": pose, "stepMm": recipe["STEP_MM"],
            "acquisition": "runtime-slicer", "parts": list(PARTS), "exceptions": [],
        })
    chapters[0]["exemplar"] = {"sweep": "breast-subareolar", "frame": 48, "referenceKind": "modeled",
                               "observation": "Locate the modeled right nipple and its base in the saved radial "
                               "orientation. The separate worked left-breast cyst remains the lesion exercise."}
    reference = {
        "frozenInputsSha256": FREEZE_SHA,
        "geometrySha256": sha256(rebuilt.read_bytes()).hexdigest(),
        "registration": setup | {"center": center.tolist(), "axes": axes.tolist()},
        "containment": contained, "chapters": expected, "cysts": {"chapters": props},
    }
    active = [row["id"] for row in rows if not row["displayOnly"]]
    request = {
        "mmPerUnit": 1.5,
        "meshes": [{"id": row["id"], "path": exports[row["id"]], "sha256": row["sha256"]}
                   for row in rows if row["id"] in active],
        "chapters": [{"id": chapter["id"], "pose": chapter["pose"], "marks": chapter["marks"], "parts": active}
                     for chapter in chapters],
    }
    if visit is not None:
        declared = visit["record"]["workedSlicer"]
        if (declared["coordinates"] != frozen["coordinates"] or declared["material"] != frozen["material"]
                or declared["parts"] != rows or declared["chapters"] != chapters):
            raise ValueError("Saved HRA cyst chapters differ from the registered geometry recipe")
    return reference, request, case, rows, chapters


def run_gate(visit, frozen_path, reference_path, output):
    frozen = freeze_data(frozen_path)
    output.mkdir(parents=True, exist_ok=True)
    reference, request, _, _, _ = make_reference(visit, frozen, output)
    if encoded(reference) != reference_path.read_bytes():
        raise ValueError("Replayed cyst reference differs from the digest-pinned witness")
    path = output / "cyst-runtime-request.json"
    path.write_bytes(encoded(request))
    proc = subprocess.run(["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(path)],
                          cwd=REPO, text=True, capture_output=True, check=True)
    cuts = json.loads(proc.stdout)
    result = {}
    for chapter in request["chapters"]:
        key = chapter["id"]
        pose = chapter["pose"]
        measured = cuts[key]
        expected = reference["chapters"][key]
        errors = {
            "contour": contour_error(np.array(expected["contourMm"]),
                                     sampled_segments(loop_segments(measured["sections"]["simple-cyst"]["loops"]),
                                                      pose), 0.5),
            "endpoints": {id_: endpoint_error(points, measured["calipers"][id_], 0.5, pose)
                          for id_, points in expected["endpointsMm"].items()},
        }
        if not errors["contour"]["pass"] or errors["contour"]["maxMm"] > 0.5:
            raise ValueError(f"Authored cyst cut exceeds its independent 0.5 mm gate: {key}")
        if not all(error["pass"] for error in errors["endpoints"].values()):
            raise ValueError(f"Authored cyst endpoint exceeds its independent 0.5 mm gate: {key}")
        if any(section["status"] == "unavailable" for section in measured["sections"].values()):
            raise ValueError(f"A closed scene shell was unavailable: {key}")
        result[key] = errors
    (output / "breast-accuracy.json").write_bytes(encoded({"pass": True, "reference": reference, "chapters": result}))
    return {"cuts": cuts, "cysts": reference["cysts"]}


def build(frozen_path, out):
    frozen = freeze_data(frozen_path)
    out.mkdir(parents=True, exist_ok=True)
    reference, _, case, rows, chapters = make_reference(None, frozen, out)
    witness = out / "cyst-reference.json"
    witness.write_bytes(encoded(reference))
    for chapter, view in zip(chapters, case["views"], strict=True):
        view["measurement"] = chapter["measurement"]
    case["limitations"] = (
        "Fictional visit. The left HRA placement, simple-fluid response, posterior enhancement, and calipers "
        "are modeled. Mammographic correlation and absence of internal color flow are assumed visit findings."
    )
    case["workedSlicer"] = {
        "coordinates": frozen["coordinates"], "runtimeSource": "hra-left-cyst", "mediaRoot": "breast-cyst-hra/",
        "material": frozen["material"], "parts": rows, "chapters": chapters,
        "reportSummary": {"requires": list(FRAME_IDS), "unavailable": "The registered cyst dimensions are unavailable."},
    }
    receipt = (STUDY / "gallery-worked/receipt.json").read_bytes()
    manifest = {
        "version": 1, "owner": "organs", "familyTitle": "Breast and axilla", "standaloneSweep": "breast-subareolar",
        "baselineManifest": BASE, "workedReceiptSha256": sha256(receipt).hexdigest(), "record": case,
        "approvedExceptions": {},
        "proposedExceptions": {"posterior-enhancement": {"part": "Simple-fluid posterior enhancement",
            "category": "acoustic-phenomenon", "chapters": list(FRAME_IDS), "evidence": "cystReference"}},
        "media": {}, "evidence": {"freeze": pin(frozen_path, "common/frozen-hra.json"),
                                "cystReference": pin(witness, "cyst/cyst-reference.json")},
        "verification": {"breastReference": "cystReference", "missingMesh": [
            {"mesh": "cyst.mesh", "affected": "breast-cyst-radial", "healthyVisit": "thyroid-normal",
             "healthy": "thyroid-right-long"}
        ]},
    }
    (out / "visit.json").write_bytes(encoded(manifest))
    run_gate(manifest, frozen_path, witness, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.freeze, args.output)
