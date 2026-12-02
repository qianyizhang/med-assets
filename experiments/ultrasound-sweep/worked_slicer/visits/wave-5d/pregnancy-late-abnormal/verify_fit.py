"""Replay exact late abnormal ports and independently check the isolated whole lumen."""

import argparse
import copy
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

from assetkit.ultrasound.runtime import runtime_file

import numpy as np
import pymeshlab
from build import ARTERY, FIT, HERE, REPO, STYLE, fit, load_part, read
from trimesh.util import concatenate
from ua_steering import RayBody
from worked_slicer.late_runtime import validate
from worked_slicer.pregnancy_runtime import modules

loader = importlib.util.spec_from_file_location(
    "late_ua_fit", (REPO / ARTERY).with_name("rebuild.py")
)
ua = importlib.util.module_from_spec(loader)
loader.loader.exec_module(ua)


def intersections(body):
    test = pymeshlab.MeshSet()
    test.add_mesh(pymeshlab.Mesh(body.vertices, body.faces.astype(np.int32)))
    test.compute_selection_by_self_intersections_per_face()
    return int(test.current_mesh().face_selection_array().sum())


def topology(body):
    faces = intersections(body)
    if not body.is_watertight or not body.is_winding_consistent or faces:
        raise ValueError(f"Bad late port topology ({faces} intersecting faces)")
    return {
        "selfIntersectingFaces": faces,
        "watertight": body.is_watertight,
        "windingConsistent": body.is_winding_consistent,
        "components": len(body.split(only_watertight=False)),
    }


def check_ports(cache, output):
    regenerated = cache / "biometry"
    regenerated_ua = cache / "ua"
    fit.write(regenerated)
    ua.generated(regenerated_ua)
    all_ports = {}
    bodies = {}
    for key in STYLE:
        part, body, path = load_part(key)
        ref = part["ref"]
        check_fit = {FIT: regenerated, ARTERY: regenerated_ua}.get(ref["record"])
        if check_fit and (check_fit / path.name).read_bytes() != path.read_bytes():
            raise ValueError(f"Exact replay differs for {key}")
        command = [
            "assetkit",
            "check-port",
            f"{ref['asset']}@{ref['revision']}:{ref['export']}",
            "--record",
            ref["record"],
            "--path",
            str(path.relative_to(REPO)),
            "--sha256",
            part["sha256"],
            "--bytes",
            str(part["bytes"]),
            "--triangles",
            str(len(body.faces)),
        ]
        checked = subprocess.run(command, cwd=REPO, text=True, capture_output=True)
        if checked.returncode:
            raise ValueError(checked.stderr)
        all_ports[key] = {"identity": json.loads(checked.stdout), "topology": topology(body)}
        shutil.copyfile(path, cache / part["file"])
        bodies[key] = (body, path)
    (output / "ports.json").write_text(json.dumps(all_ports, indent=2) + "\n")
    return bodies


def native_ua_fit(bodies):
    cord = RayBody(bodies["cord"][1])
    viewed = {}
    all_vessels = []
    for name in ("artery", "opposite-artery", "vein"):
        body, _ = bodies[name]
        all_vessels.append(body)
        points = np.concatenate([body.vertices[::3], body.triangles_center[::11]])
        if not all(cord.occupied(p) for p in points):
            raise ValueError(f"{name} leaves the packed native cord")
        viewed[name] = {"samplesInsideExactCord": len(points), "sealedTopology": topology(body)}
    joints = intersections(concatenate(all_vessels))
    if joints:
        raise ValueError(f"Arterial and nearby venous tissue cross at {joints} faces")
    chosen = RayBody(bodies["artery"][1])
    shifted = ua.paths()
    competitors = {}
    for name, side in (("opposite-artery", 0.0), ("vein", 1.35)):
        offset = ua.OFFSETS[name][0]
        competitor = RayBody(bodies[name][1])
        competitors[name] = []
        for node in ua.SAMPLE_NODES:
            point = shifted(node, offset, side)
            if not cord.occupied(point) or not competitor.occupied(point) or chosen.occupied(point):
                raise ValueError(
                    f"{name} does not supply a distinct wrong-lumen negative at node {node}"
                )
            competitors[name].append(
                {
                    "node": node,
                    "wrongLumenGateRasMm": point.tolist(),
                    "insideCordAndCompetingLumen": True,
                    "insideSelectedArtery": False,
                }
            )
    return {
        "wholeLumenContainment": viewed,
        "interpartIntersectingFaces": joints,
        "wrongLumenNegatives": competitors,
    }


def negative_repeated_site(record):
    broken = copy.deepcopy(record)
    first = next(ch["ua"] for ch in broken["chapters"] if ch["id"] == "ua")
    repeat = next(ch["ua"] for ch in broken["chapters"] if ch["id"] == "ua-repeat")
    repeat["gateVoxel"] = first["gateVoxel"]
    try:
        validate(broken)
    except ValueError as error:
        return str(error)
    raise ValueError("Aligned duplicate gate passed as a repeat")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--node", default="node")
    parser.add_argument("--visit", default=HERE / "visit.json", type=Path)
    args = parser.parse_args()
    cache = args.bundle / "cpu"
    stage = cache / "worked/tours/pregnancy"
    stage.mkdir(parents=True, exist_ok=True)
    for target in (cache / "mesh-slicer.js", cache / "worked/mesh-slicer.js"):
        shutil.copyfile(runtime_file(REPO, "mesh-slicer.js"), target)
    for name, payload in modules("pregnancy-late").items():
        (stage / name).write_bytes(payload)
    bodies = check_ports(cache, args.bundle)
    exact = native_ua_fit(bodies)
    exact["duplicateGateNegative"] = negative_repeated_site(
        read(args.visit)["record"]["workedSlicer"]
    )
    (args.bundle / "artery-fit.json").write_text(json.dumps(exact, indent=2) + "\n")
    subprocess.run(
        [
            args.node,
            str(HERE / "verify_playback.mjs"),
            str(args.visit),
            str(cache),
            str(args.bundle),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
