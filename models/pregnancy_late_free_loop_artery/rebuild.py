"""Replay the isolated modeled free-loop umbilical arterial lumen."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes
from scipy.interpolate import CubicSpline
from trimesh import Trimesh

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UNIT_MM = 1.5
CORD = Gestation("late").cord_path
SAMPLE_NODES = (6, 8)
ANCHORS = (4, 10)
ARTERY_RADIUS_MM = 1.2
VEIN_RADIUS_MM = 1.45
OFFSETS = {
    "artery": (2.48, ARTERY_RADIUS_MM),
    "opposite-artery": (-2.48, ARTERY_RADIUS_MM),
    "vein": (0.0, VEIN_RADIUS_MM),
}


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def paths():
    curve = CubicSpline(np.arange(len(CORD)), CORD, axis=0)

    def direction(t):
        return unit(curve(t, 1))

    anterior = np.array([0.0, 1.0, 0.0])

    def shifted(t, offset, side=0.0):
        tangent = direction(t)
        lateral = unit(anterior - np.einsum("...i,i->...", tangent, anterior)[..., None] * tangent)
        return curve(t) + offset * lateral + side * unit(np.cross(tangent, lateral))

    return shifted


def envelope(curve, radius):
    parameter = np.linspace(*ANCHORS, 81)
    count = 24
    path = curve(parameter)
    tangent = unit(curve(parameter + 0.001) - curve(parameter - 0.001))
    width = unit(np.cross(tangent, [0, 1, 0]))
    another = unit(np.cross(tangent, width))
    angle = np.arange(count) * 2 * np.pi / count
    vertices = (
        path[:, None, :]
        + radius
        * (
            width[:, None, :] * np.cos(angle)[None, :, None]
            + another[:, None, :] * np.sin(angle)[None, :, None]
        )
    ).reshape(-1, 3)
    vertices = np.concatenate([vertices, path[[0, -1]]])
    faces = []
    for row in range(len(path) - 1):
        for i in range(count):
            a, b = row * count + i, row * count + (i + 1) % count
            faces.extend([(a, b, a + count), (b, b + count, a + count)])
    end = (len(path) - 1) * count
    for i in range(count):
        j = (i + 1) % count
        faces.extend([(len(vertices) - 2, j, i), (len(vertices) - 1, end + i, end + j)])
    mesh = Trimesh(vertices, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    if not mesh.is_watertight or not mesh.is_winding_consistent:
        raise ValueError("Free-loop tube is open or miswound")
    return mesh


def sources():
    doc = json.loads((HERE / "inputs.json").read_bytes())
    for row in doc.values():
        raw = (REPO / row["path"]).read_bytes()
        if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"Incorrect free-loop source: {row['path']}")


def generated(output):
    sources()
    output.mkdir(parents=True, exist_ok=True)
    shifted = paths()
    claims = {}
    for key, (offset, radius) in OFFSETS.items():
        side = 1.35 if key == "vein" else 0.0
        mesh = envelope(lambda t, offset=offset, side=side: shifted(t, offset, side), radius)
        raw = mesh_bytes(mesh.vertices / UNIT_MM, mesh.faces)
        claims[key] = {
            "sha256": sha256(raw).hexdigest(),
            "bytes": len(raw),
            "triangles": len(mesh.faces),
        }
        (output / f"{key}.mesh").write_bytes(raw)
    cut = {}
    offset = OFFSETS["artery"][0]
    for node in SAMPLE_NODES:
        gate = shifted(node, offset)
        tangent = unit(shifted(node + 0.01, offset) - shifted(node - 0.01, offset))
        cut[f"node-{node}"] = {
            "gateRasMm": gate.tolist(),
            "exactCordCenterRasMm": CORD[node].tolist(),
            "arteryTangent": tangent.tolist(),
            "centerlineRasMm": (gate + np.array([-1.0, 1.0])[:, None] * tangent).tolist(),
        }
    return {"claims": claims, "sites": cut}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(generated(args.output), indent=2))


if __name__ == "__main__":
    main()
