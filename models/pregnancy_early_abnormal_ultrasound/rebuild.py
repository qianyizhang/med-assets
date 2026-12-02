"""Fit governed ectopic anatomy to the frozen worked case and write indexed scene meshes."""

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from prepare_scenes import mesh_bytes
from scipy.interpolate import PchipInterpolator
from trimesh import Trimesh
from trimesh.creation import icosphere
from trimesh.util import concatenate

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UNIT_MM = 1.5
RIGHT = np.array([39, -17, -10])
LEFT = np.array([-39, -17, -10])
OVARY_RADII = [10, 6, 7]
TUBAL = np.array([56, -13, -4])
TUBAL_OUTER = np.array([9, 7, 7.5])
TUBAL_INNER = np.array([6.5, 5.2, 5.5])
YOLK = np.array([57, -13, -3])
YOLK_OUTER = 2.45
YOLK_INNER = 1.55
POUCH = np.array([0, -43, -44])
POUCH_RADII = [19, 4, 9]
SEPARATION_AXIS = np.array([0.79409843, 0.38406676, 0.47106307])
FOLLICLES = [([-2, 0, 1], [3.4, 2.6, 3.4]), ([3, 0, -2], [2.1, 2.5, 2.2])]


def read_json(path):
    return json.loads(path.read_bytes())


def read_mesh(raw):
    vertices, faces = struct.unpack_from("<II", raw)
    if len(raw) != 8 + 12 * (vertices + faces):
        raise ValueError("Unexpected packed mesh length")
    points = np.frombuffer(raw, "<f4", vertices * 3, 8).reshape(-1, 3).astype(float)
    triangles = np.frombuffer(raw, "<u4", faces * 3, 8 + 12 * vertices).reshape(-1, 3)
    return Trimesh(points, triangles, process=False)


def pinned_sources():
    sources = read_json(HERE / "inputs.json")
    for key, source in sources.items():
        data = (REPO / source["path"]).read_bytes()
        if len(data) != source["bytes"] or sha256(data).hexdigest() != source["sha256"]:
            raise ValueError(f"Source differs from its pin: {key}")
    return sources


def donor_mesh(sources, key):
    return read_mesh((REPO / sources[key]["path"]).read_bytes())


def components(mesh):
    return sorted(mesh.split(only_watertight=False), key=lambda part: -part.volume)


def directions(values):
    return values / np.linalg.norm(values, axis=1)[:, None]


def project(mesh, target, radii, *, refine=False):
    low, high = mesh.bounds
    center = (low + high) / 2
    radius = (high - low) / 2
    part = mesh.subdivide() if refine else mesh.copy()
    part.vertices = target + directions((part.vertices - center) / radius) * radii
    return part


def ellipsoid(center, radii):
    sphere = icosphere(subdivisions=3)
    sphere.vertices = center + sphere.vertices * radii
    return sphere


def tube_fit(donor, sac):
    # Preserve the donor's one connected double-wall port with two closed
    # annular rims. A new monotone centreline places the widened ampulla
    # around the worked sac and seats the medial tube away from the ovary.
    if not donor.is_watertight or donor.euler_number != 0:
        raise ValueError("Expected the closed annular ectopic donor tube")
    span = round(float(np.ptp(donor.vertices[:, 2]) + 3 * np.ptp(sac.vertices[:, 2])))
    x = np.linspace(4, 4 + span, 120)
    axis = [4, 15, 28, 40, 44, 47, 49, 51, 63, 67, 72, 4 + span]
    y = PchipInterpolator(
        axis, [-17, -17, -17, -16, -12.5, -11.35, -12.7, -13, -13, -12.8, -12, -11]
    )(x)
    z = PchipInterpolator(axis, [-14, -3, 5, 6, 2.2, -3.7, -4, -4, -4, -3.6, -2, 0])(x)
    theta = np.arange(20) * (2 * np.pi / 20)
    points, faces = [], []
    for scale, base in ((1.055, [2.7, 2.5]), (1.041, [2.34, 2.04])):
        profile = np.sqrt(np.maximum(0, 1 - ((x - TUBAL[0]) / (scale * TUBAL_OUTER[0])) ** 2))
        ry = np.hypot(base[0], TUBAL_OUTER[1] * scale * profile)
        rz = np.hypot(base[1], TUBAL_OUTER[2] * scale * profile)
        points.append(
            np.stack(
                np.broadcast_arrays(
                    x[:, None],
                    y[:, None] + ry[:, None] * np.cos(theta),
                    z[:, None] + rz[:, None] * np.sin(theta),
                ),
                axis=-1,
            ).reshape(-1, 3)
        )
    count = len(x) * len(theta)
    for direction in (0, 1):
        offset = count * direction
        for row in range(len(x) - 1):
            for i in range(len(theta)):
                a, b = [offset + row * len(theta) + j for j in (i, (i + 1) % len(theta))]
                c, d = a + len(theta), b + len(theta)
                triangles = ((a, b, c), (b, d, c))
                faces.extend((u, w, v) if direction else (u, v, w) for u, v, w in triangles)
    for start, reverse in ((0, False), (count - len(theta), True)):
        for i in range(len(theta)):
            a, b = [start + j for j in (i, (i + 1) % len(theta))]
            c, d = a + count, b + count
            faces.extend((u, w, v) if reverse else (u, v, w) for u, v, w in ((b, a, c), (b, c, d)))
    shell = Trimesh(np.concatenate(points), faces, process=False)
    if shell.volume < 0:
        shell.invert()
    return shell


def check_frozen(frozen):
    expected = {"right": RIGHT, "left": LEFT, "ectopic": TUBAL, "pouch": POUCH}
    if (
        frozen["record"]["id"] != "pregnancy-early-abnormal"
        or any(np.any(frozen["landmarks"][key] != point) for key, point in expected.items())
        or frozen["ectopicYolk"]
        != {"centre": YOLK.tolist(), "outer": YOLK_OUTER, "inner": YOLK_INNER}
    ):
        raise ValueError("Frozen worked anatomy differs from the fit")


def build(frozen):
    check_frozen(frozen)
    sources = pinned_sources()
    ovary = donor_mesh(sources, "donor-ovary")
    outside, inside = components(donor_mesh(sources, "donor-sac"))
    yolk_out, yolk_in = components(donor_mesh(sources, "donor-yolk"))
    uterus, _normal_sac_opening = components(donor_mesh(sources, "early-uterus"))
    if (
        min(outside.volume, yolk_out.volume, uterus.volume) <= 0
        or max(inside.volume, yolk_in.volume) >= 0
    ):
        raise ValueError("Unexpected donor shell winding")
    tubal_inside = project(inside, TUBAL, TUBAL_INNER)
    fluid = tubal_inside.copy()
    fluid.invert()
    uterus.vertices *= UNIT_MM
    return {
        "uterus": uterus,
        "right-ovary": project(ovary, RIGHT, OVARY_RADII, refine=True),
        "right-follicles": concatenate(
            [ellipsoid(RIGHT + offset, radii) for offset, radii in FOLLICLES]
        ),
        "left-ovary": project(ovary, LEFT, OVARY_RADII, refine=True),
        "left-follicles": concatenate(
            [ellipsoid(LEFT + offset, radii) for offset, radii in FOLLICLES]
        ),
        "right-tube": tube_fit(donor_mesh(sources, "donor-tube"), outside),
        "tubal-wall": concatenate([project(outside, TUBAL, TUBAL_OUTER), tubal_inside]),
        "tubal-fluid": fluid,
        "ectopic-yolk": concatenate(
            [project(yolk_out, YOLK, YOLK_OUTER), project(yolk_in, YOLK, YOLK_INNER)]
        ),
        "pouch-fluid": ellipsoid(POUCH, POUCH_RADII),
    }


def write_exports(frozen, output):
    output.mkdir(parents=True, exist_ok=True)
    claims = {}
    for key, part in build(frozen).items():
        if not part.is_watertight or not part.is_winding_consistent or part.volume <= 0:
            raise ValueError(f"Unusable mesh shell: {key}")
        raw = mesh_bytes(part.vertices / UNIT_MM, part.faces)
        claims[key] = {
            "sha256": sha256(raw).hexdigest(),
            "bytes": len(raw),
            "triangles": len(part.faces),
        }
        (output / f"{key}.mesh").write_bytes(raw)
    return claims


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    claims = write_exports(read_json(arguments.frozen), arguments.output)
    print(json.dumps(claims, indent=2))


if __name__ == "__main__":
    main()
