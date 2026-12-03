"""Replay independent HRA section, probe-trajectory, and papillary shadow witnesses."""

import argparse
import json
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error, loop_segments, sampled_segments

from assetkit.ultrasound.compact import load_visit

HERE = Path(__file__).resolve().parent
BUILD = runpy.run_path(str(HERE / "build.py"))
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
SCALE = 1.5
PAPILLA = "focused-papilla"
FAT = "left-focused-fat"


def independent_cut(mesh, pose):
    width, beam = np.asarray(pose["width"]), np.asarray(pose["beam"])
    surface = mesh_plane(mesh, np.cross(width, beam), pose["contact"])
    local = (surface - pose["contact"]) * SCALE
    return np.stack([local @ width, local @ beam], axis=-1)


def coherent_intervals(segments, columns, rows):
    # Join two independently sampled crossings in the depth direction.
    result = np.zeros((len(rows), len(columns)), dtype=bool)
    for col, x in enumerate(columns):
        lo, hi = segments.transpose(1, 0, 2)
        crossing = (lo[:, 0] < x) != (hi[:, 0] < x)
        if not crossing.any():
            continue
        a, b = lo[crossing], hi[crossing]
        t = (x - a[:, 0]) / (b[:, 0] - a[:, 0])
        hits = np.sort(a[:, 1] + t * (b[:, 1] - a[:, 1]))
        if len(hits) % 2:
            continue
        result[:, col] = np.searchsorted(hits, rows) % 2 != 0
    return result


def probes(meshes, pose):
    # Dense 0.33 mm source-plane samples are independent of browser rasterization.
    width, depth = pose["fieldWidthMm"], pose["fieldDepthMm"]
    x = np.linspace(-width / 2 + .5, width / 2 - .5, 125)
    y = np.arange(.18, depth - .5, .33)
    obstacle = coherent_intervals(independent_cut(meshes[PAPILLA], pose), x, y)
    fat = coherent_intervals(independent_cut(meshes[FAT], pose), x, y)
    columns = x[obstacle.any(axis=0)]
    if not len(columns):
        raise ValueError("The reattempt lacks a registered papilla intersection")
    first = np.argmax(obstacle, axis=0)
    from scipy.ndimage import binary_erosion

    shadow = y[:, None] > y[first][None, :] + 5
    hidden = binary_erosion(fat & shadow & obstacle.any(axis=0)[None, :], iterations=2)
    positive = binary_erosion(fat & ~obstacle.any(axis=0)[None, :] & (y[:, None] > 8), iterations=2)
    if hidden.sum() < 40 or positive.sum() < 40:
        raise ValueError("Both obscured and visible tissue cohorts must survive the full trajectory")
    def take(mask):
        points = np.argwhere(mask)
        sampled = points[np.linspace(0, len(points) - 1, 24, dtype=int)]
        return np.round(np.column_stack([x[sampled[:, 1]], y[sampled[:, 0]]]), 5).tolist()
    return {
        "hiddenSamples": take(hidden), "visibleSamples": take(positive),
        "shadowCenterMm": round(float(np.mean(columns)), 4),
        "hiddenCount": int(hidden.sum()), "visibleCount": int(positive.sum()),
    }


def skin_entrance(mesh, pose):
    # Check the saved central ray against the authored exterior independently.
    sections = independent_cut(mesh, pose)
    crossings = (sections[:, 0, 0] < 0) != (sections[:, 1, 0] < 0)
    a, b = sections[crossings].transpose(1, 0, 2)
    t = -a[:, 0] / (b[:, 0] - a[:, 0])
    return float(np.min(abs(a[:, 1] + t * (b[:, 1] - a[:, 1])), initial=np.inf))


def texture_bounds(fat, torso, chapter):
    record = []
    for pose in chapter["poses"]:
        residual = skin_entrance(torso, pose)
        section = independent_cut(fat, pose)
        visible = sampled_segments(section, pose)
        if not len(visible) or residual > .5:
            raise ValueError(f"Unsupported trajectory for {chapter['id']}: {residual:.3g} mm, {len(visible)} samples")
        record.append({"contactErrorMm": round(residual, 5), "visibleFatSectionSamples": len(visible)})
    return record


def compute(visit, output):
    config = visit["record"]["workedSlicer"]
    parts = {part["id"]: part for part in config["parts"]}
    models, requests = {}, []
    for key, part in parts.items():
        pinned = BUILD["declared_part"](key)
        if part != pinned:
            raise ValueError(f"Changed HRA mesh pin {key}")
        vertices, faces = BUILD["mesh"](key)
        models[key] = Trimesh(vertices=vertices, faces=faces, process=False)
        if not part["displayOnly"]:
            requests.append({"id": key, "path": str(BUILD["mesh_path"](part)), "sha256": part["sha256"]})
    chapters = config["chapters"]
    expected = []
    for chapter in chapters:
        if chapter["pose"] != chapter["poses"][chapter["evidenceFrame"]] or chapter["marks"]:
            raise ValueError(f"Chapter lost its saved reference pose or gained unsupported calipers: {chapter['id']}")
        ids = [key for key in chapter["parts"] if not parts[key]["displayOnly"]]
        expected.append({"id": chapter["id"], "pose": chapter["pose"], "parts": ids, "marks": []})
    request = output / "runtime-request.json"
    request.write_bytes(BUILD["encoded"]({"mmPerUnit": SCALE, "meshes": requests, "chapters": expected}))
    raw = subprocess.check_output(["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(request)], cwd=REPO)
    cuts = json.loads(raw)
    witness = {"chapters": {}}
    shadow_rows = {}
    for chapter in chapters:
        key = chapter["id"]
        pose = chapter["pose"]
        cuts_here = cuts[key]
        scores = {}
        for part_id, section in cuts_here["sections"].items():
            native = sampled_segments(independent_cut(models[part_id], pose), pose)
            actual = sampled_segments(loop_segments(section.get("loops", [])), pose)
            verdict = contour_error(native, actual, .5)
            if not verdict["pass"] or verdict["maxMm"] > .5:
                raise ValueError(f"Independent section limit failed for {key}/{part_id}: {verdict}")
            scores[part_id] = verdict
        fat = next(part_id for part_id in chapter["requiredParts"] if part_id.endswith("-fat"))
        torso = next(part_id for part_id in chapter["parts"] if part_id.startswith("torso"))
        # Papilla belongs to the fitted outer envelope for direct contact at the tip.
        shell = models[torso]
        if chapter.get("shadowPart"):
            shell = shell + models[PAPILLA]
        tracked = texture_bounds(models[fat], shell, chapter)
        witness["chapters"][key] = {
            "pose": pose, "exactCut": scores, "path": tracked, "heldMeasurement": None,
        }
        if chapter.get("shadowPart"):
            replay = [probes(models, frame) for frame in chapter["poses"]]
            shadow_rows[key] = {
                "pose": pose, **replay[chapter["evidenceFrame"]],
                "scrub": [{"hidden": row["hiddenCount"], "visible": row["visibleCount"]} for row in replay],
            }
    if shadow_rows:
        values = list(shadow_rows.values())
        shift = abs(values[0]["shadowCenterMm"] - values[1]["shadowCenterMm"])
        if shift < 1:
            raise ValueError("The limited attempts have no meaningful shift in projected shadow")
        witness["shadows"] = {
            "chapters": shadow_rows, "shiftMm": round(shift, 4),
            "report": {"contains": ["BI-RADS 0. Incomplete evaluation"], "omittedMeasurements": []},
        }
    return cuts, witness


def run_gate(visit, frozen_path, reference_path, output, *, accept=False):
    frozen = json.loads(frozen_path.read_bytes())
    config = visit["record"]["workedSlicer"]
    if config["coordinates"] != frozen["coordinates"] or config["material"] != frozen["material"]:
        raise ValueError("The declared breast frame differs from the HRA freeze")
    output.mkdir(parents=True, exist_ok=True)
    cuts, witness = compute(visit, output)
    proof = BUILD["encoded"](witness)
    if not accept:
        issued_pin = visit["evidence"]["breastReference"]["sha256"]
        if sha256(reference_path.read_bytes()).hexdigest() != issued_pin:
            raise ValueError("Independent breast reference differs from its issued pin")
        replay_pin = visit["verification"].get("referenceReplaySha256", issued_pin)
        if sha256(proof).hexdigest() != replay_pin:
            raise ValueError("Independent breast reference did not replay to its pinned bytes")
    replay_path = output / "breast-accuracy.json"
    if accept or replay_path.resolve() != reference_path.resolve():
        replay_path.write_bytes(proof)
    return {"cuts": cuts, "shadows": witness.get("shadows")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visit", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    visit, _ = load_visit(args.visit)
    frozen = args.bundle / BUILD["FREEZE"]
    reference = args.output / "breast-accuracy.json"
    run_gate(visit, frozen, reference, args.output, accept=True)
    authored = json.loads(args.visit.read_bytes())
    authored["verification"].pop("referenceReplaySha256", None)
    authored["evidence"]["breastReference"] = BUILD["claim"](reference, args.bundle)
    (args.output / "visit.json").write_bytes(BUILD["encoded"](authored))


if __name__ == "__main__":
    main()
