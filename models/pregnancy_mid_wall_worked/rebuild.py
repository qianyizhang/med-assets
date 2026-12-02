"""Replay the 20-week worked aperture, omphalocele contents and cord ports."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pymeshlab
from gestational_anatomy import Gestation
from pregnancy_anatomy import tapered_segment
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes
from trimesh import Trimesh

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UNIT = 1.5
ORIGIN = np.array([-31.0, 35.0, 94.0])
RIGHT = np.array([0.2924, 0.0, 0.9563])
RIGHT /= np.linalg.norm(RIGHT)
ANTERIOR = np.array([0.0, 1.0, 0.0])
ROTATION = np.array([RIGHT, ANTERIOR, np.cross(RIGHT, ANTERIOR)])
GESTATION = Gestation("mid")

NECK_Z = 11.5
NECK_AXES = [7.5, 5.7]
APEX = [0, 39.4, NECK_Z]
BOWEL_POINTS = [
    [-3.1, 19.5, 10.4],
    [-3.4, 26, 10.2],
    [-3.5, 31.6, 9.7],
    [-2.6, 35.5, 10],
    [-0.5, 36.7, 11.7],
    [1.25, 34.1, 13.6],
    [3.3, 30.6, 13.5],
    [3.1, 27.4, 12.7],
    [2.5, 20, 12.5],
]


def maternal(points):
    return np.einsum("ij,...j->...i", ROTATION, points) + ORIGIN


def local(points):
    return np.einsum("ij,...i->...j", ROTATION, np.asarray(points) - ORIGIN)


def smooth_nodes(controls):
    points = np.asarray(controls)
    expanded = []
    for i in range(len(points) - 1):
        a, b, c, d = points[[max(0, i - 1), i, i + 1, min(i + 2, len(points) - 1)]]
        for t in (0, 1 / 3, 2 / 3):
            expanded.append(
                b
                + 0.5
                * t
                * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (-a + 3 * b - 3 * c + d)))
            )
    return np.asarray([*expanded, points[-1]])


def cord_geometry():
    control = np.around(
        np.array([GESTATION.local_coordinates(point) for point in GESTATION.cord_path]), 4
    )
    proximal = smooth_nodes(
        [
            APEX,
            [0.1, 42.8, 11.5],
            [1.6, 46.1, 12.2],
            [4.8, 48.2, 14],
            [9.2, 48.8, 17.2],
            [18.7, 42.7, 20.8],
            *control[5:9],
        ]
    )
    points = np.concatenate([proximal, control[9:]])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    blend = np.clip((arc - arc[len(proximal) - 1]) / 9, 0, 1)
    radii = 2.4 + (3.65 - 2.4) * blend**2 * (3 - 2 * blend)
    return points, radii


PROXIMAL_BOWEL = smooth_nodes(BOWEL_POINTS)
CORD_PATH, CORD_RADII = cord_geometry()


def tube(xyz, nodes, radii):
    result = np.inf
    for i, (a, b) in enumerate(zip(nodes[:-1], nodes[1:], strict=True)):
        result = np.minimum(result, tapered_segment(xyz, a, b, radii[i], radii[i + 1]))
    return result


def opening(xyz):
    x, y, z = xyz
    r2 = (x / NECK_AXES[0]) ** 2 + ((z - NECK_Z) / NECK_AXES[1]) ** 2
    depth = y - (26.4 - 0.024 * x * x - 0.025 * (z - NECK_Z) ** 2)
    return r2, depth


def sac(xyz):
    r2, depth = opening(xyz)
    t = depth / 13
    transverse = (1 - t) * (1 + 3.15 * t)
    return np.maximum(np.maximum(r2 - transverse, -t), t - 1), r2 - transverse


def membrane(xyz):
    exterior, side = sac(xyz)
    return np.maximum(exterior, -side - 0.15)


def bowel(xyz):
    outer, _side = sac(xyz)
    r2, depth = opening(xyz)
    in_neck = np.maximum(np.maximum(r2 - 1, -depth - 7.5), depth)
    return np.maximum(
        np.minimum(outer, in_neck), tube(xyz, PROXIMAL_BOWEL, [1.78] * len(PROXIMAL_BOWEL))
    )


def altered_cord(xyz):
    return tube(xyz, CORD_PATH, CORD_RADII)


def sac_fluid(xyz):
    exterior, side = sac(xyz)
    return np.maximum(exterior, side + 0.15)


def open_neck(xyz):
    # This translucent acoustic interface names the opening in the saved
    # tissue map. It does not provide a visible solid closure in the locator.
    r2, depth = opening(xyz)
    return np.maximum(np.maximum(r2 - 1, depth), -depth - 1.1)


def rim(xyz):
    r2, depth = opening(xyz)
    return np.maximum(np.maximum(1 - r2, r2 - 3.2), np.abs(depth + 0.3) - 0.85)


def open_fetus(xyz):
    r2, depth = opening(xyz)
    opening_space = np.maximum(r2 - 1, -depth - 7.5)
    return np.maximum(GESTATION.fetus(xyz), -opening_space)


def surface(field, low, high, pitch, budget, template=True):
    low = np.asarray(low)
    axes = [np.arange(a, b + pitch, pitch) for a, b in zip(low, high, strict=True)]
    values = field(np.meshgrid(*axes, indexing="ij", sparse=True))
    if any(np.min(np.take(values, [0, -1], axis=i)) <= 0 for i in range(3)):
        raise ValueError(f"{field.__name__} intersects its sample box")
    vertices, faces, _, _ = marching_cubes(values, 0, spacing=(pitch,) * 3, allow_degenerate=False)
    vertices += low
    if len(faces) > budget:
        scene = pymeshlab.MeshSet()
        scene.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices, face_matrix=faces))
        scene.meshing_decimation_quadric_edge_collapse(
            targetfacenum=budget,
            preservenormal=True,
            preservetopology=True,
            autoclean=True,
        )
        reduced = scene.current_mesh()
        vertices, faces = reduced.vertex_matrix(), reduced.face_matrix()
    shape = Trimesh(maternal(vertices) if template else vertices, faces, process=False)
    if shape.volume < 0:
        shape.invert()
    if not shape.is_watertight or not shape.is_winding_consistent:
        raise ValueError(f"Open or inconsistently wound mesh: {field.__name__}")
    return shape


def verify_sources():
    pins = json.loads((HERE / "inputs.json").read_bytes())
    for source in pins.values():
        payload = (REPO / source["path"]).read_bytes()
        if len(payload) != source["bytes"] or sha256(payload).hexdigest() != source["sha256"]:
            raise ValueError(f"Source differs from its pin: {source['path']}")


def write(destination):
    verify_sources()
    destination.mkdir(parents=True, exist_ok=True)
    fields = {
        "membrane": (membrane, [-12, 18, 2], [12, 41, 21], 0.21, 5000),
        "bowel": (bowel, [-9, 16, 5], [9, 40, 18], 0.21, 4000),
        "altered-cord": (
            altered_cord,
            CORD_PATH.min(axis=0) - 6,
            CORD_PATH.max(axis=0) + 6,
            0.44,
            8500,
        ),
        "sac-fluid": (sac_fluid, [-12, 18, 2], [12, 41, 21], 0.25, 3200),
        "neck-opening": (open_neck, [-10, 20, 3], [10, 29, 20], 0.18, 3000),
        "wall-rim": (rim, [-16, 14, -1], [16, 30, 25], 0.22, 5000),
        "open-fetus": (open_fetus, [-53, -40, -50], [53, 79, 146], 0.88, 9000),
        "native-cord": (
            GESTATION.cord,
            GESTATION.cord_path.min(axis=0) - 8,
            GESTATION.cord_path.max(axis=0) + 8,
            0.53,
            9000,
            False,
        ),
    }
    result = {}
    for key, recipe in fields.items():
        shape = surface(*recipe)
        packed = mesh_bytes(shape.vertices / UNIT, shape.faces)
        result[key] = {
            "sha256": sha256(packed).hexdigest(),
            "bytes": len(packed),
            "triangles": len(shape.faces),
        }
        (destination / f"{key}.mesh").write_bytes(packed)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(write(args.output), indent=2))


if __name__ == "__main__":
    main()
