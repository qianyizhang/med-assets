"""Replay the calibrated 32-week abnormal head, abdomen and femur meshes."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh
from delivery import decode_mesh
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UNIT = 1.5
ORIGIN = np.array([0.0, 39.0, 135.0])
X = np.array([-0.972, 0.225, 0.068])
Y = np.array([0.2244, 0.9744, -0.0157])
X /= np.linalg.norm(X)
Y -= np.dot(X, Y) * X
Y /= np.linalg.norm(Y)
AXES = np.array([X, Y, np.cross(X, Y)])
HEAD = np.array([0.0, -2.0, 156.0])
ABDOMEN = np.array([0.0, 4.6, 30.8])
HEAD_AXES = [39.07572162792215, 49.42965933356042]
ABDOMEN_AXES = [36.89689045699409, 39.16230266078928]
NOMINAL_HEAD = [40.8, 53.2]
NOMINAL_ABDOMEN = [42.9, 44.5]
LATE = Gestation("late")
HIP, KNEE = np.asarray(LATE.stage.limb_nodes[2][:2], dtype=float)
FEMUR = (HIP + KNEE) / 2
FEMUR_AXIS = (KNEE - HIP) / np.linalg.norm(KNEE - HIP)
HEAD_DONORS = ("falx", "cavum", "thalami")
ABDOMEN_DONORS = ("stomach", "umbilical-vein")


def world(points):
    return np.einsum("ij,...j->...i", AXES, points) + ORIGIN


def local(points):
    return np.einsum("ij,...i->...j", AXES, np.asarray(points) - ORIGIN)


def fit_coords(vertices, centre, actual, nominal):
    q = local(vertices)
    q[:, :2] = centre[:2] + (q[:, :2] - centre[:2]) * np.asarray(actual) / nominal
    return world(q)


def fit_field(xyz, centre, actual, nominal, name):
    x, y, z = xyz
    local = (x * nominal[0] / actual[0], centre[1] + (y - centre[1]) * nominal[1] / actual[1], z)
    template = LATE.inverse_template(local)
    from gestational_anatomy import TEMPLATE_FIELDS

    return TEMPLATE_FIELDS[name][0](template) * LATE.scale


def shell_field(xyz, centre, axes, half, fixed):
    x, y, z = map(np.asarray, xyz)
    axial = np.maximum(abs(z - centre[2]) - fixed, 0) / (half - fixed)
    return np.sqrt((x / axes[0]) ** 2 + ((y - centre[1]) / axes[1]) ** 2 + axial**2) - 1


def shell(centre, axes, half, fixed):
    azimuth = np.arange(192) * 2 * np.pi / 192
    elevations = np.linspace(-np.pi / 2, np.pi / 2, 25)[1:-1]
    heights = (half - fixed) * np.sin(elevations) + fixed * np.sign(elevations)
    if fixed:
        heights = np.sort(np.r_[heights, -fixed, fixed])
    spans = np.sqrt(1 - (np.maximum(abs(heights) - fixed, 0) / (half - fixed)) ** 2)
    points = [[0.0, 0.0, -half]]
    faces = []
    prior = None
    for z, rad in zip(heights, spans, strict=True):
        ids = np.arange(len(points), len(points) + len(azimuth))
        peers = np.roll(ids, -1)
        points.extend(
            np.column_stack(
                [
                    axes[0] * rad * np.cos(azimuth),
                    axes[1] * rad * np.sin(azimuth),
                    np.full(len(azimuth), z),
                ]
            )
        )
        if prior is None:
            faces.extend(zip(np.zeros(len(ids), dtype=int), peers, ids, strict=True))
        else:
            faces.extend(zip(prior, np.roll(prior, -1), peers, strict=True))
            faces.extend(zip(prior, peers, ids, strict=True))
        prior = ids
    stop = len(points)
    points.append([0.0, 0.0, half])
    faces.extend(zip(prior, np.roll(prior, -1), np.full(len(prior), stop), strict=True))
    return mesh_bytes(world(np.asarray(points) + centre) / UNIT, faces)


def femur_field(xyz):
    offset = np.stack(
        np.broadcast_arrays(*[a - b for a, b in zip(xyz, FEMUR, strict=True)]), axis=-1
    )
    axis = np.einsum("...j,j->...", offset, FEMUR_AXIS)
    radial = np.linalg.norm(offset - axis[..., None] * FEMUR_AXIS, axis=-1)
    return np.maximum(abs(axis) - 27.5, radial - 4.2)


def femur_mesh():
    shaft = trimesh.creation.cylinder(radius=4.2, height=55.0, sections=96)
    shaft.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], FEMUR_AXIS))
    return mesh_bytes(world(shaft.vertices + FEMUR) / UNIT, shaft.faces)


def exact_sources():
    data = json.loads((HERE / "inputs.json").read_bytes())
    for row in data.values():
        body = (REPO / row["path"]).read_bytes()
        if len(body) != row["bytes"] or sha256(body).hexdigest() != row["sha256"]:
            raise ValueError(f"Unexpected source: {row['path']}")
    return data


def write(output):
    sources = exact_sources()
    output.mkdir(parents=True, exist_ok=True)
    parts = {
        "head": shell(HEAD, HEAD_AXES, 29, 0),
        "abdomen": shell(ABDOMEN, ABDOMEN_AXES, 32, 6),
        "femur": femur_mesh(),
    }
    for keys, centre, actual, nominal in (
        (HEAD_DONORS, HEAD, HEAD_AXES, NOMINAL_HEAD),
        (ABDOMEN_DONORS, ABDOMEN, ABDOMEN_AXES, NOMINAL_ABDOMEN),
    ):
        for key in keys:
            path = REPO / sources[key]["path"]
            vertices, faces = decode_mesh(path.read_bytes(), path)
            parts[key] = mesh_bytes(
                fit_coords(vertices * UNIT, centre, actual, nominal) / UNIT, faces
            )
    result = {}
    for key, raw in parts.items():
        (output / f"{key}.mesh").write_bytes(raw)
        result[key] = {
            "sha256": sha256(raw).hexdigest(),
            "bytes": len(raw),
            "triangles": int.from_bytes(raw[4:8], "little"),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(write(args.output), indent=2))


if __name__ == "__main__":
    main()
