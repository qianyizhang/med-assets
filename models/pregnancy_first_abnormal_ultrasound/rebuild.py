"""Rebuild the registered first-trimester abnormal fetal and nuchal ports."""

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
import pregnancy_anatomy as authored
from prepare_scenes import mesh_bytes
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from skimage.measure import marching_cubes
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from worked_slicer.first_trimester_placement import place_ellipsoid

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UNIT_MM = 1.5
SCALE = 62 / 63
NT = np.array([0, -10.9, 21.5 * SCALE])
HEART = np.array([0, -1.2, 11.7 * SCALE])
STOMACH = np.array([-3.3, 3.8, -2.9 * SCALE])
CRL_CROWN = 47.4 * SCALE
CRL_RUMP = -15.6 * SCALE
CARDIAC_RADII = [3.75, 3.4, 3.65]
STOMACH_RADII = [2.9, 2.8, 3.6]
LIMBS = ("right-arm", "left-arm", "right-leg", "left-leg")
FETAL_SURFACES = (
    "calvarium",
    "falx",
    "choroid-plexus",
    "fetal-bladder",
    "nasal-bone",
    "spinal-echoes",
)


def read(path):
    return json.loads(path.read_bytes())


def mesh(raw):
    count, triangles = struct.unpack_from("<II", raw)
    if len(raw) != 8 + 12 * (count + triangles):
        raise ValueError("Unexpected packed native mesh length")
    vertices = np.frombuffer(raw, "<f4", count * 3, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, "<u4", triangles * 3, 8 + 12 * count).reshape(-1, 3)
    return Trimesh(vertices * UNIT_MM, faces, process=False)


def sources():
    items = read(HERE / "inputs.json")
    bodies = {}
    for key, entry in items.items():
        raw = (REPO / entry["path"]).read_bytes()
        if len(raw) != entry["bytes"] or sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"Source differs from pin: {key}")
        if entry["path"].endswith(".mesh"):
            bodies[key] = mesh(raw)
    return bodies


def crl_intersections(body):
    # Measure the governed donor at the original x=0, y=2.6 mm line.
    a, b = mesh_plane(body, [1, 0, 0], [0, 0, 0]).transpose(1, 0, 2)
    line = 2.6
    take = (a[:, 1] > line) != (b[:, 1] > line)
    a, b = a[take], b[take]
    values = a[:, 2] + (b[:, 2] - a[:, 2]) * (line - a[:, 1]) / (b[:, 1] - a[:, 1])
    return float(values.min()), float(values.max())


def fetal_longitudinal_fit(native):
    lower, upper = crl_intersections(native)
    # Preserve the stage proportions away from the two authored CRL landmarks.
    # Distribute the crown/rump correction smoothly in their local Z ranges.
    return PchipInterpolator(
        np.array([-30, -18, lower, -11, 39, upper, 55, 60]) * SCALE,
        np.array(
            [
                -30 * SCALE,
                -18 * SCALE,
                CRL_RUMP,
                -11 * SCALE,
                39 * SCALE,
                CRL_CROWN,
                55 * SCALE,
                60 * SCALE,
            ]
        ),
    )


def apply_longitudinal(body, fit):
    body = body.copy()
    body.vertices[:, 2] = fit(body.vertices[:, 2] * SCALE)
    return body


def saved_heart_center():
    # Anchor the front wall to the frozen phase-zero centerline. The ordinary
    # sampler applies a local tapered displacement to the modeled chamber.
    radius = CARDIAC_RADII[1]
    frozen_motion = -0.24 * 8.8
    front = brentq(
        lambda depth: depth - frozen_motion * max(0, 1 - (depth / 6) ** 2) + radius, -6, -radius
    )
    return HEART - np.array([0, front + radius, 0])


def placements(record):
    return {
        key: place_ellipsoid(REPO, record, donor, center, radii)
        for key, donor, center, radii in (
            ("heart-interface", "model-heart", saved_heart_center(), CARDIAC_RADII),
            ("stomach", "stomach", STOMACH, STOMACH_RADII),
        )
    }


def nuchal_fields(xyz):
    x, y, z = xyz
    depth = NT[1] - y
    radial = (x / 6) ** 2 + ((z - NT[2]) / 7) ** 2
    inside = radial + (depth / 4.5) ** 2 - 1
    outside = radial + (depth / 4.97) ** 2 - 1
    return {
        "nuchal-fluid": np.maximum(inside, -depth),
        "posterior-skin": np.maximum(np.maximum(outside, -inside), 0.09 - depth),
    }


def hemisphere(depth, cutoff):
    angles = np.linspace(0, np.arccos(cutoff / depth), 25)[1:]
    around = np.arange(72) * (2 * np.pi / 72)
    vertices = [[0, -depth, 0]]
    faces = []
    for index, angle in enumerate(angles):
        tip = 1 + index * len(around)
        vertices.extend(
            np.column_stack(
                [
                    6 * np.sin(angle) * np.cos(around),
                    np.full(len(around), -depth * np.cos(angle)),
                    7 * np.sin(angle) * np.sin(around),
                ]
            ).tolist()
        )
        for i in range(len(around)):
            a, b = tip + i, tip + (i + 1) % len(around)
            if index == 0:
                faces.append((0, a, b))
            else:
                c, d = a - len(around), b - len(around)
                faces.extend(((c, a, b), (c, b, d)))
    return vertices, faces, list(range(len(vertices) - len(around), len(vertices)))


def nuchal_meshes(donor):
    # The exact donor identifies the protected relationship. Regenerate the
    # source-case calibration independently of its illustrative pocket width.
    if donor.is_empty or not donor.is_watertight:
        raise ValueError("Missing r01 posterior neck fluid lineage")
    points, faces, rim = hemisphere(4.5, 0)
    cap = len(points)
    points.append([0, 0, 0])
    faces.extend((a, cap, b) for a, b in zip(rim, rim[1:] + rim[:1], strict=True))
    fluid = Trimesh(np.asarray(points) + NT, faces, process=False)

    points, faces, rim = hemisphere(4.97, 0.09)
    inner_p, inner_f, inner_rim = hemisphere(4.5, 0.09)
    offset = len(points)
    points.extend(inner_p)
    faces.extend((a + offset, c + offset, b + offset) for a, b, c in inner_f)
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        a, b, c, d = rim[i], rim[j], offset + inner_rim[i], offset + inner_rim[j]
        faces.extend(((a, c, b), (b, c, d)))
    skin = Trimesh(np.asarray(points) + NT, faces, process=False)
    for body in (fluid, skin):
        if body.volume < 0:
            body.invert()
    return {"nuchal-fluid": fluid, "posterior-skin": skin}


def limb_field(index, xyz):
    points, radii = authored.LIMB_COORDS[index], authored.LIMB_RADII[index]
    field = authored.tapered_segment(xyz, points[0], points[1], radii[0], radii[1])
    for i in (1, 2):
        section = authored.tapered_segment(xyz, points[i], points[i + 1], radii[i], radii[i + 1])
        field = authored.smooth_union(field, section, 1.5)
    return field


def limb_mesh(index, fit):
    nodes = np.array(authored.LIMB_COORDS[index])
    low, high = nodes.min(axis=0) - 7, nodes.max(axis=0) + 7
    pitch = 0.480
    axes = [np.arange(a, b + pitch, pitch) for a, b in zip(low, high, strict=True)]
    field = limb_field(index, np.meshgrid(*axes, indexing="ij", sparse=True))
    vertices, faces, _, _ = marching_cubes(field, 0, spacing=(pitch,) * 3, allow_degenerate=False)
    shape = Trimesh(vertices + low, faces, process=False)
    if shape.volume < 0:
        shape.invert()
    return apply_longitudinal(shape, fit)


def write(output):
    output.mkdir(parents=True, exist_ok=True)
    placements(load_recipe_asset(HERE / "asset.record.json"))
    donor = sources()
    fit = fetal_longitudinal_fit(donor["fetus"])
    registered = {name: apply_longitudinal(donor[name], fit) for name in ("fetus", *FETAL_SURFACES)}
    registered |= {
        **{name: limb_mesh(i, fit) for i, name in enumerate(LIMBS)},
        **nuchal_meshes(donor["donor-fluid"]),
    }
    claims = {}
    for name, body in registered.items():
        if not body.is_watertight or not body.is_winding_consistent or body.volume <= 0:
            raise ValueError(f"Unusable fitted port: {name}")
        raw = mesh_bytes(body.vertices / UNIT_MM, body.faces)
        claims[name] = {
            "sha256": sha256(raw).hexdigest(),
            "bytes": len(raw),
            "triangles": len(body.faces),
        }
        (output / f"{name}.mesh").write_bytes(raw)
    return claims


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(write(args.output), indent=2))


if __name__ == "__main__":
    main()
