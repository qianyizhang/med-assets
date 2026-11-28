"""Check the clean-packed breast ports and compare the two frozen acquisitions."""

import argparse
import hashlib
import json
import struct
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import point_cloud_utils as pcu
from build_breast import slice_segments
from delivery import read_poses, validate_mesh
from geometry import VOXEL_MM
from rebuild import OWNER, REPO, component_labels, meshset
from scipy.spatial import cKDTree


def identity(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def read_packed(path):
    raw = path.read_bytes()
    validate_mesh(raw, path)
    vertices, faces = struct.unpack_from("<2I", raw)
    points = np.frombuffer(raw, "<f4", count=vertices * 3, offset=8).reshape(-1, 3)
    triangles = np.frombuffer(raw, "<u4", count=faces * 3, offset=8 + 12 * vertices)
    return points.astype(float) * VOXEL_MM, triangles.reshape(-1, 3).astype(np.int32)


def read_reference(path):
    with np.load(path, allow_pickle=False) as arrays:
        return arrays["vertices"], arrays["faces"]


def stats(values):
    return {"p95Mm": float(np.percentile(values, 95)), "maxMm": float(values.max())}


def global_distance(source, target):
    vertices, faces = source
    triangles = vertices[faces]
    samples = np.concatenate(
        (
            vertices,
            triangles.mean(axis=1),
            *((triangles[:, i] + triangles[:, j]) / 2 for i, j in ((0, 1), (1, 2), (2, 0))),
        )
    )
    delta, _, _ = pcu.closest_points_on_mesh(samples, *target)
    return stats(delta)


def topology(vertices, faces):
    mesh = meshset(vertices, faces)
    labels = component_labels(vertices, faces)
    vertex_count = np.bincount(labels)
    face_count = np.bincount(labels[faces[:, 0]])
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, indices, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    net = np.bincount(indices, np.where(edges[:, 0] < edges[:, 1], 1.0, -1.0))
    p, q, r = vertices[faces].transpose(1, 0, 2)
    volumes = np.bincount(labels[faces[:, 0]], np.einsum("ij,ij->i", p, np.cross(q, r)) / 6)
    mesh.compute_selection_by_self_intersections_per_face()
    intersecting = mesh.current_mesh().selected_face_number()
    mesh.compute_selection_by_non_manifold_per_vertex()
    return {
        "closedShells": len(volumes),
        "nonManifoldEdges": int(np.count_nonzero(counts != 2)),
        "nonManifoldVertices": mesh.current_mesh().selected_vertex_number(),
        "isolatedVertices": int(vertex_count[face_count == 0].sum()),
        "inconsistentWindingEdges": int(np.count_nonzero(net)),
        "inwardShells": int(np.count_nonzero(volumes <= 0)),
        "degenerateFaces": int(
            np.count_nonzero(np.linalg.norm(np.cross(q - p, r - p), axis=1) < 1e-10)
        ),
        "selfIntersectingFaces": intersecting,
        "totalVolumeMm3": float(volumes.sum()),
    }


def section_samples(surface, pose):
    vertices, faces = surface
    segments = slice_segments(
        (vertices / VOXEL_MM, faces),
        *(np.asarray(pose[name]) for name in ("contact", "width", "beam")),
    )
    if not len(segments):
        raise ValueError("The protected section did not intersect the teaching surface")
    fraction = np.linspace(0, 1, 30)
    points = segments[:, :1] + (segments[:, 1:] - segments[:, :1]) * fraction[None, :, None]
    return points.reshape(-1, 2)


def section_delta(source, candidate, pose):
    original = section_samples(source, pose)
    revised = section_samples(candidate, pose)
    return {
        "caseToExport": stats(cKDTree(revised).query(original)[0]),
        "exportToCase": stats(cKDTree(original).query(revised)[0]),
    }


def silhouette_function():
    path = REPO / "records/campaigns/ultrasound-refinement/wave-1b/measure.py"
    spec = spec_from_file_location("turning_silhouette", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.silhouette


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, help="Build output including --references")
    parser.add_argument("repeat", type=Path, help="Independent build output directory")
    parser.add_argument("baseline_sweeps", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--include-trials", action="store_true")
    args = parser.parse_args()
    config = json.loads((OWNER / "reference.json").read_bytes())
    limit = config["gates"]
    silhouette = silhouette_function()
    result = {}
    for name, port in config["ports"].items():
        if name != "fibroglandular-zone" and not args.include_trials:
            continue
        path = args.replay / f"{name}.mesh"
        raw = path.read_bytes()
        if raw != (args.repeat / path.name).read_bytes():
            raise ValueError(f"Clean replays differ for {name}")
        before = read_reference(args.replay / f"{name}-case.npz")
        dense = read_reference(args.replay / f"{name}-dense.npz")
        candidate = read_packed(path)
        route = args.baseline_sweeps / port["route"]
        for rel, digest in config["acquisitionControlSha256"][port["route"]].items():
            if identity((route / rel).read_bytes())["sha256"] != digest:
                raise ValueError(f"Frozen acquisition differs: {route / rel}")
        pose = read_poses(route / "sweep.js")[port["protectedFrame"]]
        topo = topology(*candidate)
        errors = {
            "caseToExport": global_distance(before, candidate),
            "exportToCase": global_distance(candidate, before),
        }
        measure = silhouette(
            dense[0][dense[1]], candidate[0][candidate[1]], limit["turningPixelsPerMm"]
        )
        count = len(candidate[1])
        passed = (
            limit["triangleRange"][0] <= count <= limit["triangleRange"][1]
            and measure["maximumDeparturePx"] <= limit["turningSilhouetteMaximumPx"]
            and all(
                row["maxMm"] <= limit["globalBidirectionalMaximumMm"] for row in errors.values()
            )
            and all(
                value == 0
                for key, value in topo.items()
                if key not in {"closedShells", "totalVolumeMm3"}
            )
        )
        result[name] = {
            "identity": identity(raw) | {"triangles": count},
            "doubleCleanReplay": True,
            "passed": passed,
            "topology": topo,
            "globalDistance": errors,
            "turningSilhouettes": measure,
            "savedPlaneDiagnostics": section_delta(before, candidate, pose),
            "protectedFrame": port["protectedFrame"],
        }
    with args.report.open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    if not all(row["passed"] for row in result.values()):
        raise SystemExit("At least one candidate missed a decisive gate")


if __name__ == "__main__":
    main()
