"""Build the atlas-adapted right axillary node and modeled fatty hilum."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import point_cloud_utils as pcu
import pymeshlab
from axilla_anatomy import load_anatomy
from display_body import atlas, primitive_stream
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from scipy import ndimage
from skimage.measure import marching_cubes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]


def named_surface(document, binary, name):
    """Extract a checked source-native primitive and weld exact duplicates."""
    (root_index,) = document["scenes"][document.get("scene", 0)]["nodes"]
    root = document["nodes"][root_index]
    (node,) = (
        document["nodes"][i] for i in root["children"] if document["nodes"][i]["name"] == name
    )
    transforms = {"matrix", "translation", "rotation", "scale"}
    if transforms & root.keys() or transforms & node.keys():
        raise ValueError(f"Unexpected source transform for {name}")
    (primitive,) = document["meshes"][node["mesh"]]["primitives"]
    points = primitive_stream(document, binary, primitive["attributes"]["POSITION"]).reshape(-1, 3)
    vertices, inverse = np.unique(points.astype(float) * 1000, axis=0, return_inverse=True)
    faces = primitive_stream(document, binary, primitive["indices"]).reshape(-1, 3)
    return vertices, inverse[faces].astype(np.int32)


def oriented_placement(vertices, config):
    """Land the donor's long axis and efferent side in the matching scene axes."""
    long_axis = np.asarray(config["longAxisSource"], dtype=float)
    long_axis /= np.linalg.norm(long_axis)
    deep = np.asarray(config["hilarDirectionSource"], dtype=float)
    deep -= np.dot(deep, long_axis) * long_axis
    deep /= np.linalg.norm(deep)
    across = np.cross(deep, long_axis)
    source_basis = np.array([long_axis, across, deep])
    rotated = np.einsum("vj,ij->vi", vertices, source_basis)
    center = (rotated.min(axis=0) + rotated.max(axis=0)) * 0.5
    scale = np.asarray(config["spanMm"]) / np.ptp(rotated, axis=0)
    return source_basis, center, scale


def seal_capsule(vertices, faces):
    """Cap the three local capsule apertures for a closed acoustic envelope."""
    directed = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, inverse, counts = np.unique(
        np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    boundary = directed[counts[inverse] == 1]
    successors = dict(boundary.tolist())
    if len(successors) != len(boundary) or successors.keys() != set(successors.values()):
        raise ValueError("The source capsule aperture boundaries are no longer simple loops")
    new_vertices, triangles, loops = [], [], []
    while successors:
        first = next(iter(successors))
        ring = [first]
        while (next_vertex := successors.pop(ring[-1])) != first:
            ring.append(next_vertex)
        points = vertices[ring]
        if np.linalg.norm(np.ptp(points, axis=0)) > 3:
            raise ValueError("The acoustic closure exceeds the frozen aperture size")
        center_index = len(vertices) + len(new_vertices)
        triangles.append(
            np.column_stack((np.roll(ring, -1), ring, np.full(len(ring), center_index)))
        )
        new_vertices.append(points.mean(axis=0))
        loops.append(len(ring))
    if sorted(loops) != [9, 16, 23]:
        raise ValueError("Expected the original three capsule aperture loops")
    return np.vstack((vertices, new_vertices)), np.vstack((faces, *triangles)).astype(np.int32)


def capsule_field(vertices, faces, pitch, sigma):
    """Re-extract the closed capsule with a short regularization for source defects."""
    origin = np.floor(vertices.min(axis=0) / pitch - 3) * pitch
    limit = np.ceil(vertices.max(axis=0) / pitch + 4) * pitch
    axes = [
        low + np.arange(round((high - low) / pitch) + 1) * pitch
        for low, high in zip(origin, limit, strict=True)
    ]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    flat = grid.reshape(-1, 3)
    batches = np.array_split(flat, max(1, int(np.ceil(len(flat) / 200_000))))
    sdf = np.concatenate(
        [
            pcu.signed_distance_to_mesh(batch, np.ascontiguousarray(vertices), faces)[0]
            for batch in batches
        ]
    )
    field = ndimage.gaussian_filter(sdf.reshape(grid.shape[:-1]), sigma)
    _, shells = ndimage.label(field < 0)
    if shells != 1:
        raise ValueError("The closed capsule field no longer has a single occupied region")
    points, triangles, _, _ = marching_cubes(
        field, 0, spacing=(pitch,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    return points + origin, triangles


def reduce_surface(vertices, faces, count):
    model = pymeshlab.MeshSet()
    model.add_mesh(pymeshlab.Mesh(vertices.astype(np.float64), faces.astype(np.int32)))
    model.meshing_decimation_quadric_edge_collapse(
        targetfacenum=count,
        qualitythr=0.45,
        preservetopology=True,
        preservenormal=True,
        planarquadric=True,
    )
    mesh = model.current_mesh()
    return np.ascontiguousarray(mesh.vertex_matrix()), np.ascontiguousarray(mesh.face_matrix())


def placed_mesh(vertices, anatomy):
    return anatomy.node + np.einsum("vj,ij->vi", vertices, anatomy.basis) / VOXEL_MM


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Pinned HRA female skin v1.3 GLB")
    parser.add_argument("output", type=Path, help="Fresh output directory")
    parser.add_argument(
        "--references",
        action="store_true",
        help="Also emit placed reference geometry in millimetres",
    )
    args = parser.parse_args()
    config = json.loads((OWNER / "atlas_reference.json").read_bytes())
    for entry in config["sourceScripts"]:
        if hashlib.sha256((REPO / entry["path"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Modeled source changed: {entry['path']}")

    atlas_config = config["lymphNode"]
    document, binary = atlas(REPO / atlas_config["path"], atlas_config["sha256"])
    capsule = named_surface(document, binary, atlas_config["capsule"])
    source_basis, center, scale = oriented_placement(capsule[0], config["placement"])

    def local(vertices):
        return (np.einsum("vj,ij->vi", vertices, source_basis) - center) * scale

    placed_source = local(capsule[0]), capsule[1]
    field = config["acousticEnvelope"]
    closed = capsule_field(
        *seal_capsule(*placed_source), field["samplePitchMm"], field["smoothingGridSigma"]
    )
    node = reduce_surface(*closed, config["ports"]["axillary-node"]["triangles"])
    hilum_config = config["modeledHilum"]
    modeled_hilum = (
        closed[0] * np.asarray(hilum_config["axisScale"]) + np.asarray(hilum_config["offsetMm"]),
        closed[1],
    )
    hilum = reduce_surface(*modeled_hilum, config["ports"]["fatty-hilum"]["triangles"])

    anatomy = load_anatomy(args.skin)
    args.output.mkdir(parents=True)
    for name, (vertices, faces) in (("axillary-node", node), ("fatty-hilum", hilum)):
        (args.output / f"{name}.mesh").write_bytes(
            mesh_bytes(placed_mesh(vertices, anatomy), faces)
        )

    if args.references:
        reference_parts = {
            "capsule": placed_source,
            "closed-capsule": closed,
            "modeled-hilum": modeled_hilum,
        }
        for tissue in ("paracortex", "medulla"):
            vertices, faces = named_surface(document, binary, atlas_config[tissue])
            reference_parts[tissue] = local(vertices), faces
        for name, (vertices, faces) in reference_parts.items():
            scene_points = placed_mesh(vertices, anatomy) * VOXEL_MM
            np.savez(args.output / f"{name}-reference.npz", vertices=scene_points, faces=faces)
        receipt = {
            "sourceBasisRows": source_basis.tolist(),
            "sourceRotatedBoundsCenterMm": center.tolist(),
            "scaleByLocalAxis": scale.tolist(),
            "sceneBasisColumnsRas": anatomy.basis.tolist(),
            "sceneAnchorRasMm": (anatomy.node * VOXEL_MM).tolist(),
            "sceneAnchorCase": config["case"],
        }
        (args.output / "placement.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
