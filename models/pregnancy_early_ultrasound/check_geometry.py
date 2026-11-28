"""Check the early-pregnancy packed ports and the original registered planes."""

import argparse
import importlib.util
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_early_pregnancy import CROWN, FIELDS, RUMP, check_anatomy
from delivery import read_poses, validate_mesh
from geometry import VOXEL_MM
from rebuild import PORTS
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
CAMPAIGN = ROOT / "records/campaigns/ultrasound-refinement"
CAVITIES = {"uterus", "yolk-sac", "amnion"}
PLANES = {
    "uterus": (12,),
    "gestational-sac": (12, 29, 48),
    "embryo": (29, 48),
    "yolk-sac": (29,),
    "amnion": (29,),
}


def campaign_helper(wave):
    path = CAMPAIGN / wave / "measure.py"
    spec = importlib.util.spec_from_file_location(f"wave_{wave}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load comparison methods from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def packed(path):
    raw = path.read_bytes()
    validate_mesh(raw, path)
    vertices, faces = struct.unpack_from("<2I", raw)
    points = np.frombuffer(raw, "<f4", vertices * 3, 8).astype(float).reshape(-1, 3)
    indices = np.frombuffer(raw, "<u4", faces * 3, 8 + 12 * vertices).reshape(-1, 3)
    return points, indices


def shell_volumes(geometry, points, faces):
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, components = geometry.connectivity(edges)
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.bincount(components[faces[:, 0]], weights=geometry.dot(a, np.cross(b, c)) / 6)


def assess(geometry, turns, baseline, replay, poses, name):
    path = replay / f"{name}.mesh"
    original = baseline / "scenes" / f"{name.replace('-', '_')}.mesh"
    _, old_faces = packed(original)
    with np.load(replay / f"{name}-field.npz", allow_pickle=False) as frozen:
        rv, rf = frozen["vertices"], frozen["faces"]
    points, faces = packed(path)
    points *= VOXEL_MM
    dense, candidate = rv[rf], points[faces]
    topology = geometry.topology(points, faces)
    volumes = shell_volumes(geometry, points, faces)
    sign_pattern = [-1, 1] if name in CAVITIES else [1]
    topology_ok = (
        topology["components"] == len(sign_pattern)
        and topology["euler"] == 2 * len(sign_pattern)
        and np.sign(np.sort(volumes)).tolist() == sign_pattern
        and topology["signedVolumeMm3"] > 0
        and not any(
            topology[key]
            for key in (
                "openEdges",
                "nonmanifoldEdges",
                "misorientedSharedEdges",
                "degenerateTriangles",
                "intersectingNonincidentPairs",
            )
        )
    )
    turning = turns.silhouette(dense, candidate, 3)
    field_sample, mesh_sample = (geometry.samples(tris) for tris in (dense, candidate))
    distance = {}
    for label, source, target in (
        ("fieldToMesh", field_sample, mesh_sample),
        ("meshToField", mesh_sample, field_sample),
    ):
        d = cKDTree(target).query(source, workers=2)[0]
        distance[label] = dict(
            sampledP95UpperMm=float(np.percentile(d, 95)), continuousMaxUpperMm=float(d.max() + 0.5)
        )
    cuts = []
    for frame in PLANES[name]:
        pose = poses[frame]
        normal = np.cross(pose["width"], pose["beam"])
        for offset in (-1.5, 0.0, 1.5):
            origin = np.asarray(pose["contact"]) * VOXEL_MM + offset * normal
            a, b = (geometry.cut(mesh, origin, normal) for mesh in (dense, candidate))
            cut = (
                max(geometry.compare(a, b)["maxMm"], geometry.compare(b, a)["maxMm"])
                if len(a) and len(b)
                else None
            )
            cuts.append(
                dict(
                    frame=frame,
                    offsetMm=offset,
                    maximumSampledMm=cut,
                    fieldSegments=len(a),
                    meshSegments=len(b),
                )
            )
    reference_volume = shell_volumes(geometry, rv, rf).sum()
    volume_delta = float((topology["signedVolumeMm3"] / reference_volume - 1) * 100)
    bounds_error = float(
        np.max(np.abs(np.array([points.min(0), points.max(0)]) - np.array([rv.min(0), rv.max(0)])))
    )
    landmark_error = (
        max(
            float(
                np.sqrt(
                    geometry.squared_distance(
                        np.repeat([pole], len(candidate), axis=0), candidate
                    ).min()
                )
            )
            for pole in (CROWN, RUMP)
        )
        if name == "embryo"
        else None
    )
    gates = dict(
        closedMaterialWinding=bool(topology_ok),
        triangles1500To8000=1500 <= len(faces) <= 8000,
        silhouetteAtMost1Px=turning["maximumDeparturePx"] <= 1,
        distanceAtMost1_5Mm=max(d["continuousMaxUpperMm"] for d in distance.values()) <= 1.5,
        boundsAtMost1_5Mm=bounds_error <= 1.5,
        volumeDeltaAtMost3Percent=abs(volume_delta) <= 3,
        crownRumpAtMost0_2Mm=landmark_error is None or landmark_error <= 0.2,
    )
    raw = path.read_bytes()
    return dict(
        mesh=dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), triangles=len(faces)),
        baseline=geometry.identity(original) | {"triangles": len(old_faces)},
        topology=topology,
        signedShellsMm3=volumes.tolist(),
        turningSilhouette=turning,
        distance=distance,
        volumeDeltaPercent=volume_delta,
        boundsErrorMm=bounds_error,
        modeledCrownRumpLandmarkErrorMm=landmark_error,
        planeDiagnostics=cuts,
        gates=gates,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("baseline", type=Path, help="Baseline pregnancy-early sweep directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    geometry, turns = (campaign_helper(wave) for wave in ("wave-1", "wave-1b"))
    poses = read_poses(args.baseline / "sweep.js")
    results = {}
    for name in PORTS:
        result = assess(geometry, turns, args.baseline, args.replay, poses, name)
        results[name] = result
        print(name, result["gates"], flush=True)
    staged = {
        name: packed(
            args.replay / f"{name.replace('_', '-')}.mesh"
            if name.replace("_", "-") in PORTS
            else args.baseline / "scenes" / f"{name}.mesh"
        )
        for name in FIELDS
    }
    anatomy = check_anatomy(staged)
    report = {"exportChecks": results, "anatomyClearances": anatomy}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    return 0 if all(all(result["gates"].values()) for result in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
