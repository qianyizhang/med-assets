"""Refine and articulate the synthetic mid-trimester heart in fetal millimetres."""

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path

import manifold3d as mf
import numpy as np

from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

OWNER = Path(__file__).resolve().parents[1]
REV = "cardiac-parts-r01"
PARENT = "arch-fit-r02"
CENTER = np.array([-31.0, 35.0, 94.0])
AXES = np.array(json.loads((OWNER / "trunk-fit-r01.json").read_bytes())["frame"][1])
Z = (0.0, 0.0, 1.0)
Y = (0.0, 1.0, 0.0)
X = (1.0, 0.0, 0.0)


def read(raw, name):
    validate_closed_slicer_mesh(raw, name)
    nv, nf = struct.unpack_from("<II", raw)
    v = np.frombuffer(raw, "<f4", 3 * nv, 8).reshape(-1, 3)
    f = np.frombuffer(raw, "<u4", 3 * nf, 8 + 12 * nv).reshape(-1, 3)
    xyz = np.ascontiguousarray((v - CENTER) @ AXES)
    return checked(mf.Manifold(mf.Mesh64(xyz, f.astype(np.uint64))))


def checked(solid):
    if solid.status() != mf.Error.NoError or solid.is_empty():
        raise ValueError("Failed closed solid operation")
    return solid


def encode(part):
    mesh = checked(part).to_mesh64()
    xyz = mesh.vert_properties[:, :3] @ AXES.T + CENTER
    return (
        struct.pack("<II", len(xyz), len(mesh.tri_verts))
        + xyz.astype("<f4").tobytes()
        + mesh.tri_verts.astype("<u4").tobytes()
    )


def pieces(part):
    return sorted(checked(part).decompose(), key=lambda p: -p.volume())


def sculpt(vertices):
    """One deformation across myocardium, lumina and septum. Lock the valve bases and arch."""
    x, y, z = vertices.T

    def ramp(t):
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)

    def bell(v):
        return np.exp(-v * v)

    # Leftward apical taper, shorter and more rounded RV shoulder.
    front = ramp((y - 2.25) / 9) * ramp((52.15 - z) / 4) * ramp((z - 34) / 4)
    left = ramp((-x - 1) / 9)
    apex = ramp((y - 6) / 7)
    dx = -front * (1.7 + 0.85 * apex) * ramp((x + 17.4) / 8)
    dy = front * (1.18 * left * bell((x + 11) / 4.7) - 0.78 * (1 - left))
    # The interventricular sulcus must follow the displaced septal edge.
    dy -= front * 0.89 * bell((x + 4.6) / 1.9) * ramp((y - 8) / 4)
    dz = -front * (z - 43) * (0.09 + 0.16 * left) * apex
    # Shape the two posterior atrial domes without moving the caval root or flap.
    posterior = ramp((-y - 6.35) / 2.25) * bell((z - 42) / 4)
    dy += posterior * (0.5 * bell((x + 3.3) / 2) + 0.24 * bell((x + 9) / 3))
    return np.column_stack([x + dx, y + dy, z + dz])


def muscle_bridge(rv):
    # Oblique taper between septal and free-wall attachments. Trim both ends
    # to the same chamber, and remove the muscle from the blood compartment.
    rod = mf.Manifold.cylinder(12, 0.62, 0.43, 32).rotate((0, 99, 50)).translate((-4.9, 3.2, 43.55))
    bridge, remaining = rv.split(rod)
    return checked(bridge), checked(remaining)


def blood_parts(blood):
    # Coordinates below are fetal right, anterior, superior in mm.
    # The neck cut separates both ventricular outlets and the caval return.
    upper, lower = blood.split_by_plane(Z, 52.475)
    arches, caval = pieces(upper)
    core, descending = pieces(lower)
    # Oblique AV plane between the two registered leaflet sets.
    ventricles, atria = core.split_by_plane((-0.132, 1.0, 0.0), 0.83)
    lv, rv = sorted(pieces(ventricles), key=lambda p: p.bounding_box()[0])
    ra, la = atria.split_by_plane(X, -3.22)
    svc_root, ra = ra.split_by_plane(Z, 48.5)

    # Separate roots below the arch, assigning the common junction once.
    crowns, roots = arches.split_by_plane(Z, 59.62)
    pulmonary, aortic, distal = pieces(roots)
    limbs, junction = crowns.split_by_plane(Y, -0.45)
    ductus, ascending = pieces(limbs)
    trunk, branches = pulmonary.split_by_plane(Y, 6.55)
    left_branch, right_branch = sorted(pieces(branches), key=lambda p: p.bounding_box()[0])
    band, rv = muscle_bridge(rv)
    return {
        "moderator-band": band,
        "left-ventricle": lv,
        "right-ventricle": rv,
        "left-atrium": la,
        "right-atrium": ra,
        "aortic-outflow": aortic + ascending + junction + distal + descending,
        "pulmonary-outflow": trunk,
        "ductus-arteriosus": ductus,
        "left-pulmonary-branch": left_branch,
        "right-pulmonary-branch": right_branch,
        "superior-vena-cava": caval + svc_root,
    }


def wall_parts(wall):
    # The septum already occupies its own cavity in the original wall.
    upper, lower = wall.split_by_plane(Z, 52.475)
    exterior, descending, cavity = pieces(lower)
    return {
        "fetal-heart-wall": mf.Manifold.compose([exterior, cavity]),
        "great-vessel-wall": upper + descending,
    }


# Interior probes in the registered fetal frame check laterality and the
# identity of each branch independently of component sorting and file names.
WITNESSES = {
    "left-atrium": (-7.5, -5.2, 42.2),
    "right-atrium": (3.3, -4.2, 42),
    "left-ventricle": (-9.65, 6.1, 43.35),
    "right-ventricle": (0.75, 7, 43.5),
    "aortic-outflow": (-1.4, 2.08, 64.72),
    "ductus-arteriosus": (-8.19, 3.93, 63.78),
    "superior-vena-cava": (3.33, 1.46, 64.5),
    "pulmonary-outflow": (-0.26, 10.99, 54.9),
    "left-pulmonary-branch": (-12.53, 2.36, 54.9),
    "right-pulmonary-branch": (9.84, -3.58, 54.9),
}


def check_partition(parent, parts):
    for name, part in parts.items():
        count = {"fetal-heart-wall": 2, "great-vessel-wall": 2}.get(name, 1)
        if len(pieces(part)) != count or part.volume() <= 0:
            raise ValueError(f"Unexpected islands in {name}")
        if name in WITNESSES:
            marker = mf.Manifold.cube((0.1, 0.1, 0.1), center=True).translate(WITNESSES[name])
            if (marker - part).volume() > 1e-9:
                raise ValueError(f"Interior marker missing in {name}")
    total = sum(p.volume() for p in parts.values())
    merged = checked(mf.Manifold.batch_boolean(list(parts.values()), mf.OpType.Add))
    delta = abs((merged - parent).volume()) + abs((parent - merged).volume())
    overlap = abs(total - merged.volume())
    if max(delta, overlap) > 0.01:
        raise ValueError(f"Invalid partition: {delta=} {overlap=}")
    print(f"{len(parts)} parts, symmetric difference {delta:.6f} mm³, overlap {overlap:.6f} mm³")


def build():
    pins = json.loads((OWNER / f"{PARENT}.json").read_bytes())["parts"]
    outputs = {}
    for source, split in [("cardiac-blood-space", blood_parts), ("fetal-heart-wall", wall_parts)]:
        raw = (OWNER / "exports" / PARENT / f"{source}.mesh").read_bytes()
        if sha256(raw).hexdigest() != pins[source]["sha"]:
            raise ValueError("Changed input " + source)
        parent = checked(read(raw, source).warp_batch(sculpt))
        packed = {name: encode(part) for name, part in split(parent).items()}
        hydrated = {name: read(raw, name) for name, raw in packed.items()}
        check_partition(parent, hydrated)
        outputs.update(packed)
    septum = "ventricular-septum"
    raw = (OWNER / "exports" / "trunk-fit-r01" / f"{septum}.mesh").read_bytes()
    claim = json.loads((OWNER / "trunk-fit-r01.json").read_bytes())["parts"][septum]
    if sha256(raw).hexdigest() != claim["sha"]:
        raise ValueError("Changed septum")
    outputs[septum] = encode(read(raw, septum).warp_batch(sculpt))
    read(outputs[septum], septum)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, help="Write to a new directory instead of checking installed exports"
    )
    args = parser.parse_args()
    outputs = build()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        for name, raw in outputs.items():
            (args.output / f"{name}.mesh").write_bytes(raw)
    else:
        for name, raw in outputs.items():
            if (OWNER / "exports" / REV / f"{name}.mesh").read_bytes() != raw:
                raise ValueError("Replay differs: " + name)
        print("All installed parts match")
