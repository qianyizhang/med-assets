"""Replay the case-scaled and separately authored first-trimester normal meshes."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
import pregnancy_anatomy as source
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from scipy.optimize import brentq
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
NATIVE = REPO / "models/pregnancy_first_ultrasound/exports"
SCALE = 60 / 63
CRL_COORDS = [-15.6, 47.4]
NT_Z = 21.5 * SCALE
NT_INNER = -10.9
NT_SPAN = 1.5
NT_SKIN_OFFSET = 0.22
NT_SKIN_HALF = 0.25
DONORS = {
    "fetus": "r01/fetus.mesh",
    "calvarium": "calvarium-r01/calvarium.mesh",
    "nasal-bone": "fetal-detail-surfaces-r01/nasal-bone.mesh",
    "falx": "fetal-detail-surfaces-r01/falx.mesh",
    "spinal-echoes": "fetal-detail-surfaces-r01/spinal-echoes.mesh",
    "choroid-plexus": "choroid-plexus-r01/choroid-plexus.mesh",
    "fetal-bladder": "fetal-landmarks-r01/fetal-bladder.mesh",
}
ELLIPSOIDS = {
    "model-heart": ((0, -1.2, 11.7 * SCALE), (3.75, 3.4, 3.65)),
    "stomach": ((-3.3, 3.8, -2.9 * SCALE), (2.9, 2.8, 3.6)),
}
LIMBS = {"right-arm": 0, "left-arm": 1, "right-leg": 2, "left-leg": 3}


def landmarks():
    """Find the original field roots before the local case calibration."""
    lower = brentq(lambda z: source.fetus((0, 2.6, z)), -23, -12)
    upper = brentq(lambda z: source.fetus((0, 2.6, z)), 43, 52)
    return lower, upper


def fetal_z_map(native_limits):
    """Map case CRL landmarks, with bounded tapers to the unchanged 60/63 scale."""
    lower, upper = native_limits
    lower_delta, upper_delta = CRL_COORDS[0] - lower, CRL_COORDS[1] - upper
    native = np.array([-28, lower - 4, lower + 4, -6, 32, upper - 4, upper + 4, 56])
    delta = np.array([0, lower_delta, lower_delta, 0, 0, upper_delta, upper_delta, 0])
    return native, (native + delta) * SCALE


def fetal_field(xyz, native_limits):
    x, y, z = xyz
    native, worked = fetal_z_map(native_limits)
    return source.fetus((x, y, np.interp(z, worked, native)))


def nuchal(xyz, skin=False):
    x, y, z = xyz
    disk = 1 - (x / 6) ** 2 - ((z - NT_Z) / 7) ** 2
    outer = NT_INNER - NT_SPAN * np.sqrt(np.maximum(0, disk))
    if skin:
        wall = np.abs(y - outer + NT_SKIN_OFFSET) - NT_SKIN_HALF
    else:
        wall = np.maximum(y - NT_INNER, outer - y)
    return np.maximum(-disk, wall)


def limb_field(xyz, index):
    x, y, z = xyz
    points = source.LIMB_COORDS[index]
    radii = source.LIMB_RADII[index]
    result = np.full(np.broadcast(x, y, z).shape, np.inf)
    for i in range(len(points) - 1):
        part = source.tapered_segment(
            (x, y, z / SCALE), points[i], points[i + 1], radii[i], radii[i + 1]
        )
        result = source.smooth_union(result, part, 1.5)
    return result


def march(field, low, high, pitch):
    axes = [np.arange(a, b + pitch, pitch) for a, b in zip(low, high, strict=True)]
    samples = field(np.meshgrid(*axes, indexing="ij", sparse=True))
    if any(np.min(np.take(samples, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError("A worked field reaches its extraction bbox")
    points, faces, _, _ = marching_cubes(samples, 0, spacing=(pitch,) * 3, allow_degenerate=False)
    return mesh_bytes((points + low) / VOXEL_MM, faces)


def nuchal_mesh(skin):
    angles = np.arange(64) * (2 * np.pi / 64)
    slices = np.linspace(0, np.pi / 2, 19)[1:]
    vertices, faces, layers = [], [], []
    for side in (-1, 1):
        middle_y = NT_INNER - NT_SPAN if side == -1 else NT_INNER
        if skin:
            middle_y = NT_INNER - NT_SPAN - NT_SKIN_OFFSET + side * NT_SKIN_HALF
        centre = len(vertices)
        vertices.append([0, middle_y, NT_Z])
        previous = None
        for latitude in slices:
            radius, taper = np.sin(latitude), np.cos(latitude)
            y = NT_INNER - NT_SPAN * taper if side == -1 else NT_INNER
            if skin:
                y = NT_INNER - NT_SPAN * taper - NT_SKIN_OFFSET + side * NT_SKIN_HALF
            if not skin and side == 1 and latitude == slices[-1]:
                indices = layers[0]
            else:
                indices = np.arange(len(vertices), len(vertices) + len(angles))
                vertices.extend(
                    np.column_stack(
                        [
                            6 * radius * np.cos(angles),
                            np.full(len(angles), y),
                            NT_Z + 7 * radius * np.sin(angles),
                        ]
                    )
                )
            next_ids = np.roll(indices, -1)
            if previous is None:
                faces.extend(zip(np.full(len(angles), centre), indices, next_ids, strict=True))
            else:
                faces.extend(zip(previous, indices, next_ids, strict=True))
                faces.extend(zip(previous, next_ids, np.roll(previous, -1), strict=True))
            previous = indices
        layers.append(indices)
    if skin:
        lower, upper = layers
        faces.extend(zip(lower, upper, np.roll(upper, -1), strict=True))
        faces.extend(zip(lower, np.roll(upper, -1), np.roll(lower, -1), strict=True))
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    mesh.fix_normals()
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("Intersectable nuchal shell did not close")
    return mesh_bytes(mesh.vertices / VOXEL_MM, mesh.faces)


def donor_crl(vertices, faces):
    # Independent triangle/ray solve. The selected crown/rump line is x=0, y=2.6 in mm.
    points = vertices[faces] * VOXEL_MM
    a = points[:, 0]
    e1, e2 = points[:, 1] - a, points[:, 2] - a
    direction = np.array([0, 0, 1])
    h = np.cross(direction, e2)
    det = np.sum(e1 * h, axis=1)
    inv = np.divide(1, det, out=np.zeros_like(det), where=abs(det) > 1e-12)
    t = np.array([0, 2.6, 0]) - a
    u, q = np.sum(t * h, axis=1) * inv, np.cross(t, e1)
    v = q[:, 2] * inv
    intersections = np.sum(e2 * q, axis=1) * inv
    inside = (inv != 0) & (u >= 0) & (v >= 0) & (u + v <= 1)
    return min(intersections[inside]), max(intersections[inside])


def packed_meshes():
    for part, name in DONORS.items():
        path = NATIVE / name
        vertices, faces = decode_mesh(path.read_bytes(), path)
        vertices = vertices.astype(float)
        if part == "fetus":
            native, worked = fetal_z_map(donor_crl(vertices, faces))
            vertices[:, 2] = np.interp(vertices[:, 2] * VOXEL_MM, native, worked) / VOXEL_MM
        else:
            vertices[:, 2] *= SCALE
        yield part, mesh_bytes(vertices, faces)
    for part, (centre, radii) in ELLIPSOIDS.items():
        mesh = trimesh.creation.icosphere(subdivisions=3)
        yield part, mesh_bytes((mesh.vertices * radii + centre) / VOXEL_MM, mesh.faces)
    for part, is_skin in (("nt-fluid", False), ("posterior-skin", True)):
        yield part, nuchal_mesh(is_skin)
    for part, index in LIMBS.items():
        points = np.array(source.LIMB_COORDS[index]) * [1, 1, SCALE]
        yield (
            part,
            march(
                lambda xyz: limb_field(xyz, index),
                points.min(axis=0) - 6,
                points.max(axis=0) + 6,
                0.55,
            ),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    for claim in record["sources"]:
        raw = (REPO / claim["path"]).read_bytes()
        if len(raw) != claim["bytes"] or sha256(raw).hexdigest() != claim["sha256"]:
            raise ValueError(f"Source differs from the exact pin: {claim['path']}")
    meshes = dict(packed_meshes())
    for claim in record["revisions"][0]["exports"]:
        raw = meshes[claim["id"]]
        if len(raw) != claim["bytes"] or sha256(raw).hexdigest() != claim["sha256"]:
            raise ValueError(f"Named replay differs from the exact pin: {claim['id']}")
    args.output.mkdir(parents=True)
    for part, raw in meshes.items():
        (args.output / (part + ".mesh")).write_bytes(raw)


if __name__ == "__main__":
    main()
