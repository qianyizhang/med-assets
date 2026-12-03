"""Replay the left internal jugular exterior traced from the s1127 contrast CT."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_carotid import resolved_vessel, vessel_mesh
from build_study import volume
from build_thyroid import AFFINE, CT_SHA, PINS, SHAPE
from delivery import decode_mesh
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from skimage.draw import polygon
from verify_carotid import verify_levelset

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
ARTERY = "common_carotid_artery_left"
BRACHIOCEPHALIC = "brachiocephalic_vein_left"
BRACHIOCEPHALIC_SHA = "0bbfdace618a2be3a9f039dd1188cc940501d492517b741ef74b7a33cefa3f48"
VOXEL_MM = 1.5

# Native axial (z, x, y) samples of the distinct left contrast column. The first
# level passes through its inferior join with the left brachiocephalic label.
SEEDS = np.array(
    [
        (377, 111.3, 132.7),
        (380, 110.6, 133.2),
        (384, 112.5, 133.6),
        (388, 112.9, 134.1),
        (392, 114, 135),
        (396, 115.5, 136.6),
        (400, 114.1, 137.3),
        (404, 113.8, 137.6),
        (408, 114.1, 137.5),
    ]
)


def left_jugular(ct, artery):
    """Sample the local descending CT boundary around the native seeds."""
    levels = np.arange(int(SEEDS[0, 0]), int(SEEDS[-1, 0]) + 1)
    centers = np.stack([np.interp(levels, SEEDS[:, 0], SEEDS[:, i]) for i in (1, 2)], axis=1)
    angles = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    directions = np.stack((np.cos(angles), np.sin(angles)))
    radii = np.arange(0, 6.125, 0.125)  # Native voxels.
    eligible = (radii >= 1.5) & (radii <= 5.25)
    edges = []
    for z, center in zip(levels, centers, strict=True):
        crop = ct[102:127, 124:146, z].astype(float)
        xy = (center - [102, 124])[:, None, None] + directions[:, :, None] * radii
        hu = nd.map_coordinates(nd.gaussian_filter(crop, 0.55), xy, order=1, mode="nearest")
        # Narrower bounds than the right trace keep the lateral inferior streak
        # and the medial bright interfaces out of the left vessel envelope.
        score = -np.gradient(hu, radii, axis=1) - 1.6 * (radii - 3.25) ** 2
        edges.append(radii[eligible][score[:, eligible].argmax(axis=1)])
    padded = np.pad(edges, ((1, 1), (0, 0)), mode="edge")
    edges = nd.median_filter(padded, size=(3, 5), mode="wrap")[1:-1]
    edges = nd.gaussian_filter(edges, (0.55, 1.0), mode=("nearest", "wrap"))
    trace = np.zeros_like(artery, dtype="u1")
    for z, center, radius in zip(levels, centers, edges, strict=True):
        x, y = polygon(*(center[:, None] + directions * radius), shape=ct.shape[:2])
        trace[x, y, z] = 1
    if np.any(trace & artery):
        raise ValueError("Traced left jugular crosses the distinct source left carotid label")
    return trace


def verify_trace(ct, artery, confluence, trace):
    points = np.column_stack(np.nonzero(trace))
    first, last = int(SEEDS[0, 0]), int(SEEDS[-1, 0])
    if not np.array_equal(np.unique(points[:, 2]), np.arange(first, last + 1)):
        raise ValueError("Left jugular trace has an unexpected axial range or gap")
    bounds = tuple(
        slice(max(0, a - 3), b + 4) for a, b in zip(points.min(0), points.max(0), strict=True)
    )
    region = trace[bounds] > 0
    shell = nd.binary_dilation(region, iterations=2) & ~region
    intensity = float(np.median(ct[bounds][region]))
    adjacent = float(np.median(ct[bounds][shell]))
    components = nd.label(region)[1]
    layers = np.moveaxis(trace[:, :, first : last + 1] > 0, -1, 0)
    adjacent_overlap = int(np.count_nonzero(layers[1:] & layers[:-1], axis=(1, 2)).min())
    contrast_by_slice = []
    for z, layer in zip(range(first, last + 1), layers, strict=True):
        surround = nd.binary_dilation(layer, iterations=2) & ~layer
        axial_ct = ct[:, :, z]
        contrast_by_slice.append(float(np.median(axial_ct[layer]) - np.median(axial_ct[surround])))
    inferior = points[points[:, 2] == first]
    confluence_mm = float(
        cKDTree(np.column_stack(np.nonzero(confluence))).query(inferior)[0].min() * VOXEL_MM
    )
    artery_mm = float(
        cKDTree(np.column_stack(np.nonzero(artery))).query(points)[0].min() * VOXEL_MM
    )
    if (
        components != 1
        or np.any(trace & artery)
        or adjacent_overlap == 0
        or any(nd.label(layer)[1] != 1 for layer in layers)
        or intensity - adjacent <= 60
        or min(contrast_by_slice) <= 0
        or confluence_mm > 3
    ):
        raise ValueError("Left jugular trace fails continuity, contrast, or vessel separation")
    return {
        "axialSlices": [first, last],
        "voxels": len(points),
        "components": int(components),
        "minAdjacentAxialOverlapVoxels": adjacent_overlap,
        "medianContrastColumnHu": intensity,
        "medianTwoVoxelShellHu": adjacent,
        "medianDifferenceHu": intensity - adjacent,
        "axialMedianDifferencesHu": contrast_by_slice,
        "inferiorDistanceToLeftBrachiocephalicMm": confluence_mm,
        "minDistanceToLeftCarotidMm": artery_mm,
        "leftCarotidOverlapVoxels": 0,
    }


def verify_closed_mesh(packed, export_id):
    vertices, triangles = decode_mesh(packed, export_id)
    faces = vertices[triangles].astype(float)
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    undirected = np.sort(triangles, axis=1)
    edges = np.concatenate((triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]))
    if len(np.unique(undirected, axis=0)) != len(triangles) or not np.all(np.any(normals, axis=1)):
        raise ValueError("Left jugular mesh contains duplicate or degenerate triangles")
    edge_keys, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    _, direction_counts = np.unique(edges, axis=0, return_counts=True)
    if not np.all(counts == 2) or not np.all(direction_counts == 1):
        raise ValueError("Left jugular mesh has open, nonmanifold, or misoriented edges")
    adjacency = csr_matrix(
        (np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(vertices), len(vertices))
    )
    components = connected_components(adjacency, directed=False, return_labels=False)
    euler = len(vertices) - len(edge_keys) + len(triangles)
    face_offsets = faces - vertices.mean(axis=0)
    signed_volume = float(np.einsum("ij,ij->i", face_offsets[:, 0], normals).sum() / 6)
    if components != 1 or euler != 2 or signed_volume <= 0:
        raise ValueError("Expected one outward closed left jugular shell without holes")
    return {
        "vertices": len(vertices),
        "triangles": len(triangles),
        "connectedComponents": int(components),
        "boundaryEdges": 0,
        "nonManifoldEdges": 0,
        "eulerCharacteristic": euler,
        "signedVolumeMm3": signed_volume * VOXEL_MM**3,
        "boundsVoxel": [vertices.min(axis=0).tolist(), vertices.max(axis=0).tolist()],
    }


def rebuild(case):
    ct = volume(case / "ct.nii.gz", CT_SHA, "<i2", SHAPE, AFFINE)
    artery = volume(case / f"segmentations/{ARTERY}.nii.gz", PINS[ARTERY], "u1", SHAPE, AFFINE)
    confluence = volume(
        case / f"segmentations/{BRACHIOCEPHALIC}.nii.gz", BRACHIOCEPHALIC_SHA, "u1", SHAPE, AFFINE
    )
    trace = left_jugular(ct, artery)
    evidence = verify_trace(ct, artery, confluence, trace)
    field = resolved_vessel(trace)
    verify_levelset(trace, field)
    packed = vessel_mesh(field)
    return packed, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--case", type=Path, required=True, help="Pinned public s1127 CT and labels"
    )
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    (revision,) = record["revisions"]
    (port,) = revision["exports"]
    packed, trace = rebuild(args.case)
    digest = sha256(packed).hexdigest()
    topology = verify_closed_mesh(packed, port["id"])
    if (digest, len(packed), topology["triangles"]) != (
        port["sha256"],
        port["bytes"],
        port["triangles"],
    ):
        raise ValueError("The left trace display differs from the retained packed identity")
    evidence = {"sha256": digest, "bytes": len(packed), "trace": trace, "mesh": topology}
    args.work.mkdir(parents=True)
    path = args.work / f"{port['id']}.mesh"
    path.write_bytes(packed)
    (args.work / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"{digest}  {len(packed)} bytes  {path}")


if __name__ == "__main__":
    main()
