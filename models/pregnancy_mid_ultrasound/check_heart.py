"""Measure the adapted heart, the exact scene neighbors, and the saved probe cuts."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import ImagingGrid
from build_breast import section_mask
from build_gestational import read_tracks
from check_geometry import packed
from delivery import read_poses
from geometry import VOXEL_MM
from gestational_anatomy import Gestation
from rebuild_heart import signed_distance
from scipy.spatial import cKDTree
from verify_pregnancy import plane_segments, rasterize
from med_assets import mesh_topology

NEIGHBORS = (
    "fetus",
    "lungs",
    "spine",
    "trachea",
    "diaphragm",
    "left_atrium",
    "right_atrium",
    "left_ventricle",
    "right_ventricle",
    "superior_vena_cava",
    "aortic_outflow",
    "pulmonary_outflow",
)


def identity(path):
    raw = path.read_bytes()
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def surface_samples(vertices, faces):
    a, b, c = vertices[faces].transpose(1, 0, 2)
    return np.vstack((vertices, (a + b + c) / 3, (a + b) / 2, (b + c) / 2, (c + a) / 2))


def distribution(samples, mesh):
    distances = signed_distance(samples, *mesh)
    return {
        "minimumMm": float(distances.min()),
        "maximumMm": float(distances.max()),
        "absoluteP95Mm": float(np.percentile(np.abs(distances), 95)),
        "insideFraction": float(np.mean(distances < 0)),
        "samples": len(samples),
    }


def crossing_pairs(a, b):
    """Count cross-mesh triangle pairs using the campaign's separating axes."""
    left_centers, right_centers = a.mean(axis=1), b.mean(axis=1)
    left_radius = np.linalg.norm(a - left_centers[:, None, :], axis=2).max(axis=1)
    right_radius = np.linalg.norm(b - right_centers[:, None, :], axis=2).max(axis=1)
    broad_pairs = cKDTree(left_centers).sparse_distance_matrix(
        cKDTree(right_centers),
        left_radius.max() + right_radius.max() + 1e-8,
        output_type="coo_matrix",
    )
    close = broad_pairs.data <= left_radius[broad_pairs.row] + right_radius[broad_pairs.col] + 1e-8
    left, right = broad_pairs.row[close], broad_pairs.col[close]
    lower = np.maximum(a.min(axis=1)[left], b.min(axis=1)[right])
    upper = np.minimum(a.max(axis=1)[left], b.max(axis=1)[right])
    overlaps = (lower <= upper + 1e-8).all(axis=1)
    a, b = a[left[overlaps]], b[right[overlaps]]
    edge_a, edge_b = np.roll(a, -1, axis=1) - a, np.roll(b, -1, axis=1) - b
    normal_a = np.cross(edge_a[:, 0], edge_a[:, 1])
    normal_b = np.cross(edge_b[:, 0], edge_b[:, 1])
    axes = np.concatenate(
        (
            normal_a[:, None, :],
            normal_b[:, None, :],
            np.cross(edge_a[:, :, None, :], edge_b[:, None, :, :]).reshape(-1, 9, 3),
            np.cross(normal_a[:, None, :], edge_a),
            np.cross(normal_b[:, None, :], edge_b),
        ),
        axis=1,
    )
    tolerance = 1e-8 * np.linalg.norm(axes, axis=2)
    proj_a = np.einsum("pvc,pac->pav", a - a[:, :1], axes)
    proj_b = np.einsum("pvc,pac->pav", b - a[:, :1], axes)
    separated = (proj_a.max(axis=2) < proj_b.min(axis=2) - tolerance) | (
        proj_b.max(axis=2) < proj_a.min(axis=2) - tolerance
    )
    return int(np.sum(~separated.any(axis=1)))


def compare_neighbors(meshes, baseline):
    summaries = {}
    samples = {revision: surface_samples(*mesh) for revision, mesh in meshes.items()}
    for name in NEIGHBORS:
        path = baseline / "scenes" / f"{name}.mesh"
        points, faces = neighbor = packed(path)
        neighbor_samples = surface_samples(*neighbor)
        summaries[name] = {
            **identity(path),
            "revisions": {
                revision: dict(
                    heartToNeighbor=distribution(samples[revision], neighbor),
                    neighborToHeart=distribution(neighbor_samples, (vertices, triangles)),
                    crossingTrianglePairs=crossing_pairs(vertices[triangles], points[faces]),
                )
                for revision, (vertices, triangles) in meshes.items()
            },
        }
    return summaries


def saved_cuts(baseline, refined, candidate):
    pose_path = baseline / "sweep.js"
    track = next(track for track in read_tracks() if track["id"] == "pregnancy-mid-heart")
    grid = ImagingGrid(track["sectorDepthMm"])
    results = []
    old = baseline / "scenes" / "heart.mesh"
    poses = read_poses(pose_path)
    vertices, faces = candidate
    for frame in sorted(stop["frame"] for stop in track["stops"]):
        pose = poses[frame]
        previous = rasterize(plane_segments(old, pose, VOXEL_MM), grid)
        adapted = rasterize(plane_segments(refined, pose, VOXEL_MM), grid)
        contact, width, beam = (np.array(pose[key]) for key in ("contact", "width", "beam"))
        regenerated = (
            section_mask(
                (vertices / VOXEL_MM, faces), contact, width, beam, grid.x[0], grid.y[:, 0]
            )
            & grid.field
        )
        if not adapted.any() and not previous.any():
            continue
        if not np.array_equal(adapted, regenerated):
            raise ValueError(
                f"Frame {frame}: independent packed cut and raster regeneration disagree"
            )
        counts = int(previous.sum()), int(adapted.sum())
        results.append(
            dict(
                frame=frame,
                oldRasterPixels=counts[0],
                adaptedRasterPixels=counts[1],
                changedPixels=int(np.count_nonzero(previous ^ adapted)),
                oldToAdaptedDice=2 * int(np.count_nonzero(previous & adapted)) / sum(counts),
                exactRasterCutAgreement=True,
            )
        )
    return {"poses": identity(pose_path), "frames": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("replay_a", type=Path)
    parser.add_argument("replay_b", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    baseline = args.baseline / "scenes" / "heart.mesh"
    path = args.replay_a / "heart.mesh"
    pinned = Path(__file__).parent / "exports/r02/heart.mesh"
    if identity(path) != identity(args.replay_b / "heart.mesh") or identity(path) != identity(
        pinned
    ):
        raise ValueError("The two separate replays do not reproduce the pinned heart bytes")

    model = Gestation("mid")
    candidate = packed(path)
    vertices, faces = candidate
    template = np.column_stack(model.local_coordinates(vertices.T))
    anatomy = np.load(args.replay_a / "heart-reference.npz")
    mature = anatomy["atlas_vertices"], anatomy["atlas_faces"]
    dense = anatomy["vertices"], anatomy["faces"]
    samples = surface_samples(template, faces)
    topology = mesh_topology.topology(vertices, faces)
    clean_keys = (
        "openEdges",
        "nonmanifoldEdges",
        "misorientedSharedEdges",
        "degenerateTriangles",
        "intersectingNonincidentPairs",
    )
    if (
        len(faces) != 3500
        or topology["components"] != 1
        or topology["euler"] != 2
        or any(topology[key] for key in clean_keys)
        or topology["signedVolumeMm3"] <= 0
    ):
        raise ValueError("The replayed heart is not a single clean, outward 3,500-triangle shell")

    context = compare_neighbors({"r01": packed(baseline), "r02": candidate}, args.baseline)
    for name in ("fetus", "lungs", "spine", "trachea"):
        if context[name]["revisions"]["r02"]["crossingTrianglePairs"]:
            raise ValueError(f"Adapted heart crosses {name}")
    if context["fetus"]["revisions"]["r02"]["heartToNeighbor"]["insideFraction"] != 1:
        raise ValueError("Adapted heart lies outside the fetal exterior")

    receipt = {
        "r01": identity(baseline),
        "r02": {**identity(path), "triangles": len(faces), "byteIdenticalIndependentReplays": 2},
        "topology": topology,
        "templateBoundsMm": [template.min(axis=0).tolist(), template.max(axis=0).tolist()],
        "sourceComparison": {
            "atlasToAdapted": distribution(surface_samples(*mature), (template, faces)),
            "adaptedToAtlas": distribution(samples, mature),
            "denseFitToPacked": distribution(dense[0], (template, faces)),
            "packedToDenseFit": distribution(samples, dense),
        },
        "neighbors": context,
        "savedCuts": saved_cuts(args.baseline, path, candidate),
    }
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
