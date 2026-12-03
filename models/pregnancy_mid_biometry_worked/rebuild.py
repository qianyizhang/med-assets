"""Replay 20-week worked biometry surfaces and bilateral shaft/digit ports."""

import argparse
import math
from hashlib import sha256
from pathlib import Path

import gestational_anatomy as authored
import numpy as np
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
NATIVE = REPO / "models/pregnancy_mid_ultrasound/exports"
MID = authored.Gestation("mid")
AXES = np.array([[0.2924, 0, 0.9563], [0, 1.0, 0], [-0.9563, 0, 0.2924]])
u, _, vh = np.linalg.svd(AXES)
ROTATION = u @ vh
CENTRE = np.array([-31.0, 35.0, 94.0])
CASES = {
    "normal": (47, 178, 153, 33),
    "abnormal": (46, 173, 146, 32),
    "limited": (48, 180, 156, 34),
}
HEAD = np.array([0.0, -1.6, 105.8])
ABDOMEN = np.array([0.0, 2.4, 16.1])
HEAD_NATIVE = np.array([22.6, 28.1])
ABDOMEN_NATIVE = np.array([22.8, 22.2])
HEAD_DONORS = {
    "cavum": "neuro-face-r01/cavum.mesh",
    "falx": "neuro-face-r01/falx.mesh",
    "thalami": "thalami-r01/thalami.mesh",
}
ABDOMEN_DONORS = {"stomach": "r04/stomach.mesh", "umbilical-vein": "r04/umbilical-vein.mesh"}
DIGIT_DONORS = {"hand": "r04/hands.mesh", "foot": "feet-q12-r01/feet.mesh"}
SHAFTS = {"right-forearm": 0, "left-forearm": 1, "right-lower-leg": 2, "left-lower-leg": 3}
HIP, KNEE = np.asarray(MID.stage.limb_nodes[2][:2], dtype=float)
FEMUR_CENTRE = (HIP + KNEE) / 2
FEMUR_AXIS = (KNEE - HIP) / np.linalg.norm(KNEE - HIP)


def world(points):
    return np.einsum("...j,ij->...i", points, ROTATION) + CENTRE


def local(points):
    return np.einsum("...j,ji->...i", np.asarray(points) - CENTRE, ROTATION)


def radii(circumference, width):
    """Replay the authored Ramanujan-calibrated semiaxes from the saved recipe."""
    a = width * 0.5
    b = 1.2 * a
    for _ in range(16):
        b += (circumference - math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))) / 3.4
    return np.array([a, b])


def shape(kind):
    bpd, hc, ac, fl = CASES[kind]
    return radii(hc, bpd), radii(ac, ac / math.pi * 0.97), fl


def fit_field(source, centre, axes, native):
    """Inverse AP/lateral placement used by the frozen authored sampler."""

    def field(xyz):
        x, y, z = xyz
        return source(
            (x * native[0] / axes[0], centre[1] + (y - centre[1]) * native[1] / axes[1], z)
        )

    return field


def section_shape(centre, axes, half_depth, fixed_range):
    def field(xyz):
        x, y, z = xyz
        axial = np.maximum(abs(z - centre[2]) - fixed_range, 0) / (half_depth - fixed_range)
        return np.sqrt((x / axes[0]) ** 2 + ((y - centre[1]) / axes[1]) ** 2 + axial**2) - 1

    return field


def shell(centre, axes, half_depth, fixed_range):
    angles = np.arange(192) * (2 * np.pi / 192)
    rings = np.linspace(-np.pi / 2, np.pi / 2, 25)[1:-1]
    heights = (half_depth - fixed_range) * np.sin(rings) + fixed_range * np.sign(rings)
    if fixed_range:
        heights = np.sort(np.r_[heights, -fixed_range, fixed_range])
    levels = np.maximum(abs(heights) - fixed_range, 0) / (half_depth - fixed_range)
    spans = np.sqrt(1 - levels**2)
    points = [[0.0, 0.0, -half_depth]]
    faces = []
    previous = None
    for z, radius in zip(heights, spans, strict=True):
        keys = np.arange(len(points), len(points) + len(angles))
        following = np.roll(keys, -1)
        points.extend(
            np.column_stack(
                (
                    axes[0] * radius * np.cos(angles),
                    axes[1] * radius * np.sin(angles),
                    np.full(len(angles), z),
                )
            )
        )
        if previous is None:
            faces.extend(zip(np.zeros(len(keys), dtype=int), following, keys, strict=True))
        else:
            faces.extend(zip(previous, np.roll(previous, -1), following, strict=True))
            faces.extend(zip(previous, following, keys, strict=True))
        previous = keys
    top = len(points)
    points.append([0.0, 0.0, half_depth])
    faces.extend(zip(previous, np.roll(previous, -1), np.full(len(previous), top), strict=True))
    return mesh_bytes(world(np.asarray(points) + centre) / VOXEL_MM, faces)


def femur_field(xyz, length):
    offset = np.stack(
        np.broadcast_arrays(*[v - c for v, c in zip(xyz, FEMUR_CENTRE, strict=True)]), axis=-1
    )
    axial = np.sum(offset * FEMUR_AXIS, axis=-1)
    radial = np.linalg.norm(offset - axial[..., None] * FEMUR_AXIS, axis=-1)
    return np.maximum(abs(axial) - length / 2, radial - 2.6)


def femur(length):
    mesh = trimesh.creation.cylinder(radius=2.6, height=length, sections=96)
    transform = trimesh.geometry.align_vectors([0, 0, 1], FEMUR_AXIS)
    mesh.apply_transform(transform)
    return mesh_bytes(world(mesh.vertices + FEMUR_CENTRE) / VOXEL_MM, mesh.faces)


def shaft(index, side):
    _, joint, terminal, _ = np.asarray(MID.stage.limb_nodes[index], dtype=float)
    shift = np.array([1.55 * side, 0, 0])
    return joint + shift, terminal + shift


def bone_field(xyz, index, side):
    x, y, z = xyz
    a, b = shaft(index, side)
    capsule = authored.tapered_segment(xyz, a, b, 1.1, 1.1)
    limits = np.maximum(
        np.maximum(15 - abs(x), 15 - y), np.maximum(y - 39, np.maximum(-43 - z, z - 49))
    )
    return np.maximum(capsule, limits)


def bones(index):
    meshes = []
    for side in (-1, 1):
        a, b = shaft(index, side)
        lo, hi = np.minimum(a, b) - 2, np.maximum(a, b) + 2
        pitch = 0.45
        axes = [np.arange(low, high + pitch, pitch) for low, high in zip(lo, hi, strict=True)]
        samples = bone_field(np.meshgrid(*axes, indexing="ij", sparse=True), index, side)
        points, faces, _, _ = marching_cubes(
            samples, 0, spacing=(pitch,) * 3, allow_degenerate=False
        )
        meshes.append(trimesh.Trimesh(vertices=points + lo, faces=faces, process=False))
    combined = trimesh.util.concatenate(meshes)
    return mesh_bytes(world(combined.vertices) / VOXEL_MM, combined.faces)


def fit_donor(path, centre, axes, native):
    vertices, faces = decode_mesh(path.read_bytes(), path)
    points = local(vertices.astype(float) * VOXEL_MM)
    points[:, :2] = centre[:2] + (points[:, :2] - centre[:2]) * axes / native
    return mesh_bytes(world(points) / VOXEL_MM, faces)


def repair_folded_left_foot(vertices, faces):
    # The pinned donor leaves a folded valence-three subdivision at this toe.
    # Replace its enclosed fan with its original oriented boundary triangle.
    folded = 2735
    incident = np.flatnonzero(np.any(faces == folded, axis=1))
    expected = [[2734, 2774, 2735], [2735, 2774, 2776], [2735, 2776, 2734]]
    if not np.array_equal(faces[incident], expected):
        raise ValueError("The pinned left-foot repair neighborhood changed")
    retained = np.ones(len(faces), dtype=bool)
    retained[incident] = False
    repaired = np.vstack((faces[retained], [2734, 2774, 2776]))
    ids, inverse = np.unique(repaired, return_inverse=True)
    return vertices[ids], inverse.reshape(-1, 3)


def split_digits(kind):
    path = NATIVE / DIGIT_DONORS[kind]
    vertices, faces = decode_mesh(path.read_bytes(), path)
    # The two distal trees have no bridge and no vertex on the fetal midline.
    lateral = local(vertices * VOXEL_MM)[:, 0]
    sided = lateral[faces]
    if np.any(np.min(sided, axis=1) * np.max(sided, axis=1) <= 0):
        raise ValueError("The governed digit port crosses fetal laterality")
    for side, sign in (("right", 1), ("left", -1)):
        selected = faces[sign * lateral[faces[:, 0]] > 0]
        ids, inverse = np.unique(selected.ravel(), return_inverse=True)
        points, triangles = vertices[ids], inverse.reshape(-1, 3)
        if side == "left" and kind == "foot":
            points, triangles = repair_folded_left_foot(points, triangles)
        yield side + "-" + kind, mesh_bytes(points, triangles)


def packed_meshes():
    for kind in CASES:
        head, abdomen, length = shape(kind)
        yield f"{kind}-head", shell(HEAD, head, 29, 0)
        yield f"{kind}-femur", femur(length)
        for name, donor in HEAD_DONORS.items():
            yield f"{kind}-{name}", fit_donor(NATIVE / donor, HEAD, head, HEAD_NATIVE)
        # The abnormal AC plane cuts the open defect. Preserve ordinary playback there.
        if kind != "abnormal":
            yield f"{kind}-abdomen", shell(ABDOMEN, abdomen, 28, 6)
            for name, donor in ABDOMEN_DONORS.items():
                yield f"{kind}-{name}", fit_donor(NATIVE / donor, ABDOMEN, abdomen, ABDOMEN_NATIVE)
    for part, index in SHAFTS.items():
        yield part, bones(index)
    for kind in DIGIT_DONORS:
        yield from split_digits(kind)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    for source in record["sources"]:
        data = (REPO / source["path"]).read_bytes()
        if len(data) != source["bytes"] or sha256(data).hexdigest() != source["sha256"]:
            raise ValueError(f"Unexpected donor identity: {source['path']}")
    meshes = dict(packed_meshes())
    for claim in record["revisions"][0]["exports"]:
        data = meshes[claim["id"]]
        if len(data) != claim["bytes"] or sha256(data).hexdigest() != claim["sha256"]:
            raise ValueError(f"Replay differs from the registered bytes: {claim['id']}")
    args.output.mkdir(parents=True)
    for part, mesh in meshes.items():
        (args.output / (part + ".mesh")).write_bytes(mesh)


if __name__ == "__main__":
    main()
