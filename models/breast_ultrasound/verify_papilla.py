"""Check the focused native papilla against its frozen surfaces and probe footprint."""

import argparse
import json
import shutil
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
from build_breast import read_breast_tracks
from delivery import read_poses
from rebuild_papilla import PRIOR_SHA256, ROUTE
from verify import (
    global_distance,
    identity,
    read_packed,
    read_reference,
    section_delta,
    topology,
)
from verify_breast_contact import MAX_RESIDUAL_MM, verify_route

from med_assets.ultrasound import mesh_measurement

def verify_contact(route, candidate, scratch):
    track = next(track for track in read_breast_tracks() if track["id"] == ROUTE)
    track["assetRoot"] = f"sweeps/{ROUTE}"
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        root = Path(folder)
        stage = root / track["assetRoot"]
        (stage / "scenes").mkdir(parents=True)
        (stage / "sweep.js").symlink_to(route / "sweep.js")
        for part in ("torso", "areola"):
            relative = f"scenes/{part}.mesh"
            (stage / relative).symlink_to(route / relative)
        shutil.copyfile(candidate, stage / "scenes/nipple.mesh")
        observations = StringIO()
        with redirect_stdout(observations):
            errors = verify_route(root, track, MAX_RESIDUAL_MM[ROUTE])
        return {
            "passed": not errors,
            "observations": observations.getvalue().splitlines(),
            "errors": errors,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("replay", "repeat", "baseline_sweeps", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()

    candidate = args.replay / "nipple.mesh"
    raw = candidate.read_bytes()
    if raw != (args.repeat / "nipple.mesh").read_bytes():
        raise ValueError("Focused papilla clean replays differ")
    route = (args.baseline_sweeps / ROUTE).resolve()
    previous = (route / "scenes/nipple.mesh").read_bytes()
    if identity(previous)["sha256"] != PRIOR_SHA256:
        raise ValueError("The focused nipple baseline differs from the signed replay input")
    prior = tuple(np.ascontiguousarray(a) for a in read_reference(args.replay / "nipple-case.npz"))
    dense = read_reference(args.replay / "nipple-dense.npz")
    delivered = tuple(np.ascontiguousarray(a) for a in read_packed(candidate))
    count = len(delivered[1])
    stats = topology(*delivered)
    turning = mesh_measurement.silhouette(dense[0][dense[1]], delivered[0][delivered[1]], 3)
    distances = {
        "caseToExport": global_distance(prior, delivered),
        "exportToCase": global_distance(delivered, prior),
    }
    pose = read_poses(route / "sweep.js")[48]
    contact = verify_contact(route, candidate, args.report.parent)
    gates = {
        "triangles1500To8000": 1500 <= count <= 8000,
        "twoClosedOutwardShells": stats["closedShells"] == 2
        and not any(
            value for key, value in stats.items() if key not in {"closedShells", "totalVolumeMm3"}
        ),
        "turningSilhouetteAtMost1Px": turning["maximumDeparturePx"] <= 1,
        "distanceAtMost1_5Mm": max(value["maxMm"] for value in distances.values()) <= 1.5,
        "deformedProbeContact": contact["passed"],
    }
    report = {
        "mesh": identity(raw) | {"triangles": count},
        "previousMesh": identity(previous),
        "doubleCleanReplayMatches": True,
        "topology": stats,
        "turningSilhouette": turning,
        "globalDistance": distances,
        "savedFrame": 48,
        "savedPlaneDiagnostics": section_delta(prior, delivered, pose),
        "probeContact": contact,
        "gates": gates,
    }
    with args.report.open("x") as output:
        output.write(json.dumps(report, indent=2) + "\n")
    if not all(gates.values()):
        raise SystemExit("At least one focused papilla gate failed")


if __name__ == "__main__":
    main()
