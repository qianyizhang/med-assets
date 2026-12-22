"""Pulmonary venous return, ventricular relief and two leaflet configurations."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import manifold3d as mf
import numpy as np
from cardiac_parts import OWNER, checked, encode, pieces, read

REV = "cardiac-parts-r02"
PARENT = "cardiac-parts-r01"
M = mf.Manifold


def source(revision, role):
    asset = json.loads((OWNER / "asset.record.json").read_bytes())["assets"][0]
    record = next(r for r in asset["revisions"] if r["revisionId"] == revision)
    item = next(i for i in record["exports"] if i["id"] == role)
    raw = (OWNER / item["localPath"]).read_bytes()
    if sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError("Source identity changed: " + role)
    return read(raw, role)


def merge(parts):
    return checked(M.batch_boolean(list(parts), mf.OpType.Add))


def course(points, padding=0):
    """Tapered segments with round joins. Last coordinate is the local radius."""
    nodes = [M.sphere(r + padding, 24).translate((x, y, z)) for x, y, z, r in points]
    return merge(M.batch_hull([a, b]) for a, b in zip(nodes[:-1], nodes[1:], strict=True))


# Fetal RAS millimetres. The right pair passes behind the right atrium,
# anterior to the descending aorta. Terminate at the modeled lung boundary.
VEINS = {
    "left-superior-pulmonary-vein": [
        (-9, -6, 44.1, 0.87),
        (-10.4, -8.1, 44.5, 0.78),
        (-12, -8.6, 45.1, 0.7),
        (-16, -7, 46.2, 0.64),
    ],
    "left-inferior-pulmonary-vein": [
        (-9, -6, 41.4, 0.87),
        (-10.3, -8.2, 41.1, 0.76),
        (-12, -8.9, 40.9, 0.72),
        (-16, -8.4, 39.4, 0.64),
    ],
    "right-superior-pulmonary-vein": [
        (-6.1, -6.5, 44, 0.84),
        (-4.8, -8.9, 44.3, 0.76),
        (-2, -9.05, 44.7, 0.74),
        (3, -9.3, 45.1, 0.72),
        (10, -7.4, 46.4, 0.65),
    ],
    "right-inferior-pulmonary-vein": [
        (-6.1, -6.5, 41.2, 0.83),
        (-4.8, -8.8, 41, 0.75),
        (-2, -9.1, 40.8, 0.73),
        (3, -9.7, 40.5, 0.71),
        (9, -7.6, 40.2, 0.64),
    ],
}


def connect_veins(parts):
    lung = source("arch-fit-r01", "lungs")
    la = parts["left-atrium"]
    wall = parts["fetal-heart-wall"]
    sleeves = []
    for name, way in VEINS.items():
        lumen = course(way)
        if (lumen ^ la).volume() < 0.25 or (lumen ^ lung).volume() <= 0:
            raise ValueError("Unseated venous course: " + name)
        inlet = checked(lumen - la - lung)
        sleeve = checked(course(way, 0.34) - lung - la)
        if len(pieces(inlet)) != 1 or len(pieces(sleeve)) != 1:
            raise ValueError("Unexpected venous islands: " + name)
        parts[name] = inlet
        sleeves.append(sleeve)
    shell = merge(sleeves)
    for role in ["right-atrium", "great-vessel-wall", "aortic-outflow", "ventricular-septum"]:
        if (shell ^ parts[role]).volume() > 0.0001:
            raise ValueError("Venous collision: " + role)
    parts["fetal-heart-wall"] = checked(wall - merge(course(w, 0.34) for w in VEINS.values()))
    parts["pulmonary-vein-walls"] = checked(shell - merge(course(w) for w in VEINS.values()))


# Paired LV papillary projections and coarser RV relief, with bases buried
# in muscle. Carve actual recesses in the two cavity solids.
RELIEF = {
    "left": [
        [(-13.7, 10.3, 41, 1.25), (-11.3, 7.2, 41, 0.96), (-10, 4.3, 41.4, 0.61)],
        [(-12.5, 10.6, 47.5, 1.24), (-10.5, 7.6, 46.6, 0.89), (-9.1, 4.1, 45.1, 0.54)],
        [(-13, 10.4, 43.3, 0.51), (-13.5, 7.7, 43.6, 0.49), (-14.9, 5.5, 44, 0.21)],
    ],
    "right": [
        [(3.9, 9.4, 40.6, 1.38), (2.5, 7, 41, 0.97), (2.1, 4.25, 41.4, 0.57)],
        [(-3.7, 9.8, 47, 1.08), (-2.1, 7.1, 46, 0.79), (-0.9, 4.45, 45.1, 0.47)],
        [(4.9, 5.5, 45.5, 0.67), (3.2, 7.4, 45.3, 0.58), (1.7, 10.2, 45.8, 0.69)],
    ],
}


def sculpt(parts):
    for side, paths in RELIEF.items():
        role = side + "-ventricle"
        lumen = parts[role]
        for path in paths:
            if (course(path) ^ parts["fetal-heart-wall"]).volume() < 0.01:
                raise ValueError("Unattached papillary base")
        muscle, remaining = lumen.split(merge(course(p) for p in paths))
        print(side, [round(p.volume(), 3) for p in pieces(muscle)])
        if len(pieces(muscle)) != len(paths) or len(pieces(remaining)) != 1:
            raise ValueError("Check papillary attachments")
        parts[role] = checked(remaining)
        parts[side + "-papillary-relief"] = checked(muscle)


# Centers, radial axes, forward depth direction, semi-axes and cusp count.
# AV hinge planes are offset. The pulmonary and aortic roots diverge.
VALVES = {
    "mitral": ((-6.65, -0.06, 42.83), (1, 0.132, 0), (0, 0, 1), (-0.132, 1, 0), 2.77, 3.16, 2),
    "tricuspid": ((1.56, 1.045, 42.85), (1, 0.132, 0), (0, 0, 1), (-0.132, 1, 0), 2.85, 3.06, 3),
    "aortic": ((-6.36, 5.56, 52.475), (1, 0, 0), (0, 1, 0), (0.7, 0, 1), 2.92, 2.24, 3),
    "pulmonary": ((1.59, 9.35, 52.475), (1, 0, 0), (0, 1, 0), (-0.33, 0.55, 0.88), 2.96, 2.61, 3),
}


def leaflet(name, opened):
    """A scalloped hinge ring and bowed cusps with a shared rim.

    Adjacent scallops meet along commissures. Closed cusps meet at the
    center. The free margins fold downstream when opening.
    """
    center, u, v, normal, a, b, count = VALVES[name]
    av = name in ("mitral", "tricuspid")

    def unit(x):
        return np.array(x) / np.linalg.norm(x)

    u, v, n = map(unit, (u, v, normal))
    verts = []
    faces = []
    steps, rings = 96, 18
    for sign in (-1, 1):
        start = len(verts)
        for j in range(rings + 1):
            s = j / rings
            for i in range(steps):
                angle = 2 * np.pi * i / steps
                # Offset the meeting line, especially between unequal mitral
                # leaflets. Each scallop rises to the adjacent commissures.
                sweep = 0.32 * np.sin(angle) if count == 2 else 0.12 * np.sin(angle + 0.3)
                lobe = 0.5 - 0.5 * np.cos(count * (angle + sweep + 0.18 * s))
                commissure = (1 - lobe) ** 8
                if opened:
                    r = 1 - s * (0.31 + 0.21 * lobe)
                    lift = 1.6 if av else 1.12
                    bow = (0.29 if av else -0.24) * lobe * np.sin(np.pi * s)
                    h = 0.09 * lobe * (1 - s) + lift * s * (0.67 + 0.48 * lobe) + bow
                else:
                    r = 1 - 0.974 * s
                    # Opposing pockets rise toward their shared seam. Keep
                    # the annular perimeter fixed in both configurations.
                    h = 0.055 * s + np.sin(np.pi * s) * (0.235 * commissure - 0.235 * lobe)
                # Give the oblique leaflet a resolvable thickness in the field.
                xyz = (
                    center
                    + r * (a * np.cos(angle) * u + b * np.sin(angle) * v)
                    + (h + sign * (0.34 if opened else 0.31)) * n
                )
                verts.append(xyz)

        def idx(j, i, start=start):
            return start + j * steps + i % steps

        for j in range(rings):
            for i in range(steps):
                quad = [idx(j, i), idx(j, i + 1), idx(j + 1, i + 1), idx(j + 1, i)]
                if sign < 0:
                    quad.reverse()
                faces.extend([quad[:3], [quad[0], *quad[2:]]])
        if not opened:
            tip = len(verts)
            verts.append(center + (0.055 + sign * 0.31) * n)
            faces.extend([[idx(rings, i), idx(rings, i + sign), tip] for i in range(steps)])
    for j in [0, rings] if opened else [0]:
        for i in range(steps):
            x, y = idx(j, i), idx(j, i + 1)
            quad = [y, x, x - start, y - start]
            if j:
                quad.reverse()
            faces.extend([quad[:3], [quad[0], *quad[2:]]])
    tri = np.array(faces, dtype=np.uint64)
    if np.cross(u, v) @ n < 0:
        tri = tri[:, ::-1].copy()
    sheet = checked(M(mf.Mesh64(np.array(verts), tri)))
    if not av:
        return sheet
    # Paired supports run from papillary tips to the ventricular surface.
    side = "left" if name == "mitral" else "right"
    for path, angles in zip(RELIEF[side][:2], ((60, 81), (16, 37)), strict=True):
        tip = path[-1][:3]
        for i in angles:
            anchor = np.array(verts[idx(rings - 2, i)]) - 0.09 * n
            strand = course([(*tip, 0.165), (*anchor, 0.125)])
            sheet = checked(sheet + strand)
    if len(pieces(sheet)) != 1:
        raise ValueError("Unattached chord")
    return sheet


def build():
    record = json.loads((OWNER / "asset.record.json").read_bytes())["assets"][0]
    parent = next(r for r in record["revisions"] if r["revisionId"] == PARENT)
    parts = {item["id"]: source(PARENT, item["id"]) for item in parent["exports"]}
    connect_veins(parts)
    sculpt(parts)
    for name in VALVES:
        for opened in [False, True]:
            state = "open" if opened else "closed"
            parts[name + "-valve-" + state] = leaflet(name, opened)
    for name, solid in parts.items():
        raw = encode(solid)
        result = read(raw, name)
        if result.volume() <= 0 or len(pieces(result)) != len(pieces(solid)):
            raise ValueError("Invalid reimport: " + name)
        yield name, raw


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    target = parser.parse_args().output
    outputs = dict(build())
    if target:
        target.mkdir(parents=True, exist_ok=False)
    for role, raw in outputs.items():
        filename = (target or OWNER / "exports" / REV) / (role + ".mesh")
        if target:
            filename.write_bytes(raw)
        elif raw != filename.read_bytes():
            raise ValueError("Changed export: " + role)
    print("Checked", len(outputs), "parts")
