"""Replay the illustrative atlas-adapted fetal heart exterior in the 20-week pose."""

import argparse
from pathlib import Path

import numpy as np
import point_cloud_utils
import pymeshlab
from display_body import atlas, primitive_stream, ras_from_gltf
from geometry import VOXEL_MM
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes
from scipy.ndimage import binary_fill_holes, distance_transform_edt, gaussian_filter
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from skimage.measure import marching_cubes

SOURCE = Path("models/heart/exports/texture-pack-r02/heart.glb")
SOURCE_SHA256 = "3e98b4c78ecc561d8ba1a80135ece91f23cabdd68837b2db4a8c23f6cd3c33f3"
ADULT_ORIGIN_MM = (-20, 17, 53)
STRETCH = (0.176, 0.253, 0.23)
ROTATION_DEGREES_XYZ = (17, 24, 17)
TEMPLATE_ORIGIN_MM = (-3.2, 0.65, 44.2)
CHAMBER_NAMES = ("left_atrium", "right_atrium", "left_ventricle", "right_ventricle")
PITCH_MM = 0.22
TARGET_TRIANGLES = 3500


def fitted_source():
    document, binary = atlas(SOURCE, SOURCE_SHA256)
    (node,) = document["nodes"]
    if node["name"] != "Heart | source surface" or any(
        k in node for k in ("matrix", "rotation", "scale")
    ):
        raise ValueError("The adult heart rest surface or its orientation changed")
    (primitive,) = document["meshes"][node["mesh"]]["primitives"]
    points = primitive_stream(document, binary, primitive["attributes"]["POSITION"]).reshape(-1, 3)
    faces = primitive_stream(document, binary, primitive["indices"]).reshape(-1, 3)
    rotation = Rotation.from_euler("xyz", ROTATION_DEGREES_XYZ, degrees=True).as_matrix()
    local_mm = (ras_from_gltf(points) * 1000 - ADULT_ORIGIN_MM) * STRETCH
    return np.einsum("ij,vj->vi", rotation, local_mm) + TEMPLATE_ORIGIN_MM, faces


def signed_distance(points, vertices, faces):
    return point_cloud_utils.signed_distance_to_mesh(
        np.ascontiguousarray(points, dtype=np.float64),
        np.ascontiguousarray(vertices, dtype=np.float64),
        np.ascontiguousarray(faces, dtype=np.int32),
    )[0]


def neighbor(model, name):
    points, faces = model.mesh(name)
    # The contextual checks and fit use the same precision as the delivered scene ports.
    world_mm = points.astype("<f4").astype(np.float64) * VOXEL_MM
    return np.column_stack(model.local_coordinates(world_mm.T)), faces


def chamber_envelope(model):
    """Convex fit margin of the existing schematic chamber shells."""
    points = np.concatenate([neighbor(model, name)[0] for name in CHAMBER_NAMES])
    hull = ConvexHull(points)
    hull_faces = hull.simplices.copy()
    a, b, c = points[hull_faces].transpose(1, 0, 2)
    flipped = np.einsum("ij,ij->i", np.cross(b - a, c - a), hull.equations[:, :3]) < 0
    hull_faces[flipped] = hull_faces[flipped, ::-1]
    # Keep only referenced hull vertices for the distance query.
    indices, faces = np.unique(hull_faces, return_inverse=True)
    return points[indices], faces.reshape(-1, 3)


def smooth_union(a, b, transition_mm):
    along_blend = np.maximum(transition_mm - np.abs(a - b), 0) / transition_mm
    return np.minimum(a, b) - 0.25 * transition_mm * along_blend**2


def adapt(model):
    points, faces = fitted_source()
    lo = points.min(axis=0) - 6
    hi = points.max(axis=0) + 6
    axes = [np.arange(a, b + PITCH_MM, PITCH_MM) for a, b in zip(lo, hi, strict=True)]
    xyz = np.column_stack([q.ravel() for q in np.meshgrid(*axes, indexing="ij")])
    shape = tuple(map(len, axes))
    original = signed_distance(xyz, points, faces).reshape(shape)

    # Close the adult label's through-cut as an exterior adaptation. The operation
    # acts in fetal millimetres and keeps the remaining source outline.
    inside = original <= 0
    radius_mm = 3.25
    dilated = distance_transform_edt(~inside, sampling=PITCH_MM) <= radius_mm
    enclosed = (distance_transform_edt(dilated, sampling=PITCH_MM) > radius_mm) | inside
    enclosed = binary_fill_holes(enclosed)
    exterior = np.where(enclosed, np.minimum(-0.5 * PITCH_MM, original), original)

    # Fit only the outer envelope around the retained chamber models. The shallow
    # medial lung margin avoids overlap with the exact pre-existing display shells.
    envelope = signed_distance(xyz, *chamber_envelope(model)).reshape(shape)
    lungs = signed_distance(xyz, *neighbor(model, "lungs")).reshape(shape)
    corrected = smooth_union(exterior, envelope - 0.42, 1.15)
    corrected = -smooth_union(-corrected, lungs - 0.10, 0.35)
    corrected = gaussian_filter(corrected, 0.80)
    if any(np.min(np.take(corrected, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError("The fitted heart reaches its extraction bounds")

    vertices, triangles, _, _ = marching_cubes(
        corrected, 0, spacing=(PITCH_MM,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    return vertices + lo, triangles


def simplify(vertices, faces):
    meshes = pymeshlab.MeshSet()
    meshes.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices, face_matrix=faces))
    meshes.meshing_decimation_quadric_edge_collapse(
        targetfacenum=TARGET_TRIANGLES,
        qualitythr=0.45,
        preservenormal=True,
        preservetopology=True,
        planarquadric=True,
        planarweight=0.001,
        autoclean=True,
    )
    simplified = meshes.current_mesh()
    return simplified.vertex_matrix(), simplified.face_matrix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", action="store_true", help="Save fitted reference surfaces")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    model = Gestation("mid")
    vertices, faces = adapt(model)
    points, triangles = simplify(vertices, faces)
    if args.reference:
        source_vertices, source_faces = fitted_source()
        np.savez(
            args.output / "heart-reference.npz",
            vertices=vertices,
            faces=faces,
            atlas_vertices=source_vertices,
            atlas_faces=source_faces,
        )
    world_mm = np.column_stack([model.point(point, "template") for point in points]).T
    (args.output / "heart.mesh").write_bytes(mesh_bytes(world_mm / VOXEL_MM, triangles))
    print(f"{len(faces):,} fitted triangles → {len(triangles):,} packed")


if __name__ == "__main__":
    main()
