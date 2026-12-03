"""Check the fitted ports, exact contact, insertion, and signed signal."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pregnancy_anatomy as native
import pymeshlab
from build import (
    FIRST,
    HERE,
    LIMITED,
    OS,
    REPO,
    STYLE,
    UNIT_MM,
    fitted,
    hits,
    project,
    read,
    segments,
)
from build import part as checked_part
from fit_abdomen import outer_contact_offsets
from prepare_scenes import mesh_bytes
from worked_slicer.pregnancy_runtime import modules

from assetkit.recipe_inputs import load_recipe_asset
from assetkit.ultrasound.runtime import runtime_file


def exact_port(part, body):
    ref = part["ref"]
    path = ref["record"]
    owner = load_recipe_asset(REPO / path)
    export = next(
        e
        for r in owner["revisions"]
        if r["revisionId"] == ref["revision"]
        for e in r["exports"]
        if e["id"] == ref["export"]
    )
    key = f"{ref['asset']}@{ref['revision']}:{ref['export']}"
    process = subprocess.run(
        [
            "assetkit",
            "check-port",
            key,
            "--record",
            path,
            "--path",
            export["path"],
            "--sha256",
            part["sha256"],
            "--bytes",
            str(part["bytes"]),
            "--triangles",
            str(len(body.faces)),
        ],
        check=True,
        cwd=REPO,
        text=True,
        capture_output=True,
    )
    return REPO / export["path"], json.loads(process.stdout)


def topology(body):
    trial = pymeshlab.MeshSet()
    trial.add_mesh(pymeshlab.Mesh(body.vertices, body.faces.astype(np.int32)))
    trial.compute_selection_by_self_intersections_per_face()
    count = int(trial.current_mesh().face_selection_array().sum())
    if not body.is_watertight or not body.is_winding_consistent or count:
        raise ValueError(f"Fitted geometry is open, miswound or self-intersecting ({count} faces)")
    return dict(
        watertight=body.is_watertight,
        windingConsistent=body.is_winding_consistent,
        selfIntersectingFaces=count,
        components=len(body.split(only_watertight=False)),
    )


def nearest_on_cut(body, pose, point):
    edges = segments(body, pose)
    a, b = edges.transpose(1, 0, 2)
    delta = b - a
    length = np.einsum("ij,ij->i", delta, delta)
    offset = np.einsum("ij,ij->i", point - a, delta) / np.maximum(length, 1e-12)
    hits = a + np.clip(offset, 0, 1)[:, None] * delta
    return float(np.min(np.linalg.norm(hits - point, axis=1)))


def poses(visit, ordinary, bodies):
    config = visit["record"]["workedSlicer"]
    torso = bodies["torso"]
    report = {}
    for ch, row in zip(config["chapters"], ordinary["frozen"], strict=True):
        physical = ch["probeTimeline"]["rows"]
        points = [value[0] for value in physical]
        beams = [value[2] for value in physical]
        deviations = outer_contact_offsets(torso.vertices / UNIT_MM, torso.faces, points, beams)
        assert np.max(np.abs(deviations)) < 1e-8
        crop = ch["poseTimeline"]["rows"]
        between = (np.asarray(points) - np.asarray([entry[0] for entry in crop])) * UNIT_MM
        normals = [frame["normal"] for frame in row["frames"]]
        residuals = np.einsum("ij,ij->i", between, normals)
        assert np.max(np.abs(residuals)) < 1e-8
        report[ch["id"]] = {
            "exactNativeSkinMm": float(np.max(np.abs(deviations))),
            "coplanarErrorMm": float(np.max(np.abs(residuals))),
        }
    return report


def parts_and_replay(output, temp):
    replay = temp / "replayed-exports"
    fitted.write(replay)
    bodies, port_results = {}, {}
    for key in STYLE:
        spec, body = checked_part(key)
        source, port_result = exact_port(spec, body)
        if (
            spec["ref"]["asset"] == "anatomy:authored:pregnancy-first-abnormal"
            and (replay / spec["file"]).read_bytes() != source.read_bytes()
        ):
            raise ValueError(f"Replay differs for {key}")
        target = temp / spec["file"]
        if "meshToVoxel" in spec:
            # CPU mode verification uses the already registered geometry as a diagnostic input.
            target.write_bytes(mesh_bytes(body.vertices / UNIT_MM, body.faces))
        else:
            shutil.copyfile(source, target)
        bodies[key] = body
        port_results[key] = {"identity": port_result, "topology": topology(body)}
    (output / "ports.json").write_text(json.dumps(port_results, indent=2) + "\n")
    return bodies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--visit", default=HERE / "visit.json", type=Path)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    temp = args.bundle / "cpu"
    runtime = temp / "worked/tours/pregnancy"
    runtime.mkdir(parents=True, exist_ok=True)
    for path in [temp / "mesh-slicer.js", temp / "worked/mesh-slicer.js"]:
        shutil.copyfile(runtime_file(REPO, "mesh-slicer.js"), path)
    for key, data in modules("pregnancy-first").items():
        (runtime / key).write_bytes(data)
    bodies = parts_and_replay(args.bundle, temp)
    ordinary = read(args.bundle / "ordinary/frozen.json")
    visit = read(args.visit)
    chapter = next(
        ch for ch in visit["record"]["workedSlicer"]["chapters"] if ch["id"] == "first-cord"
    )
    insertion = project(chapter["pose"], np.array([0, 10, 2 * fitted.SCALE]))
    cord = nearest_on_cut(bodies["cord"], chapter["pose"], insertion)
    fetal = nearest_on_cut(bodies["fetus"], chapter["pose"], insertion)
    cord_ends = hits(segments(bodies["cord"], chapter["pose"]), [0, 0], [0, 1])
    body_ends = hits(segments(bodies["fetus"], chapter["pose"]), [0, 0], [0, 1])
    if len(cord_ends) != 2 or len(body_ends) != 2:
        raise ValueError("Fetal insertion central ray does not cross the cord and abdominal wall")
    if not cord_ends[0] < body_ends[0] < insertion[1] < cord_ends[1] < body_ends[1]:
        raise ValueError("Fetal insertion no longer crosses the anterior abdominal wall")
    maternal = load_recipe_asset(REPO / FIRST)
    reuse = load_recipe_asset(REPO / LIMITED)
    source_frame = maternal["revisions"][0]["frame"]
    canal_frame = reuse["revisions"][0]["frame"]
    if any(
        canal_frame[key] != source_frame[key]
        for key in ("convention", "units", "axes", "case", "millimetresPerUnit")
    ):
        raise ValueError("Maternal canal is outside the exact 12-week frame")
    os_gap = float(abs(native.cavity(OS)))
    if os_gap > 0.5:
        raise ValueError("Internal os does not reach the modeled amniotic cavity")
    proof = {
        "nativeProbeContacts": poses(visit, ordinary, bodies),
        "internalOs": {
            "maternalFrame": source_frame,
            "positionMm": OS,
            "cavityBoundaryGapMm": os_gap,
        },
        "cordInsertion": {
            "cropPointMm": insertion.tolist(),
            "cordBoundaryMm": cord,
            "fetalWallMm": fetal,
            "cordSpanMm": cord_ends.tolist(),
            "fetalSpanMm": body_ends.tolist(),
        },
    }
    (args.bundle / "fit-proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    subprocess.run(
        [
            args.node,
            str(HERE / "verify_modes.mjs"),
            str(args.visit),
            str(temp),
            str(args.bundle / "modes.json"),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
