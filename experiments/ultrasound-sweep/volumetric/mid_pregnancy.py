"""Bake the three overlapping mid-pregnancy fields directly from the corrected masters."""

import argparse
import zlib
from pathlib import Path

import numpy as np
from detail_grid import Grid, chest, thigh
from scipy import ndimage as nd

from med_assets.ultrasound.ledger import digest, read
from models.pregnancy_mid_ultrasound.owner_inputs import fitted_surfaces, load_scene
from sites.workbench.validation.bake_regional_volumes import unpack
from sites.workbench.validation.raster import Raster
from sites.workbench.volumetric import RegionalBundle

PROTECTED = {
    "wall-fetal-bladder",
    "wall-umbilical-arteries",
    "wall-native-cord",
    "wall-renal-pelves",
    "bio-right-foot",
    "bio-right-hand",
    "bio-right-forearm",
}
HIDDEN = {"thorax-aortic-outflow", "thorax-pulmonary-outflow", "thorax-superior-vena-cava"}
MID = "pregnancy-mid"
UA = "wall-umbilical-arteries"
BLADDER = "wall-fetal-bladder"
CORD = "wall-native-cord"
ILIAC = "iliac-wings"
THYMUS = "thymus"


def tissue(label, name, color, impedance, attenuation, scatter):
    return dict(
        id=label,
        name=name,
        color="#" + color,
        impedance=impedance,
        attenuation=attenuation,
        scatter=scatter,
    )


PELVIS = [
    tissue(88, "Pelvic soft tissue", "a98b7e", 1.59, 0.56, 0.41),
    tissue(89, "Bladder boundary", "d7a88b", 1.72, 0.57, 0.62),
    tissue(90, "Bladder fluid", "5c9f89", 1.48, 0.02, 0.007),
    tissue(91, "Umbilical arterial wall", "c07661", 1.79, 0.63, 0.68),
    tissue(92, "Umbilical arteries", "4978b6", 1.49, 0.12, 0.032),
    tissue(93, "Ossified ilia", "edd8b7", 3.27, 3.7, 0.75),
    tissue(94, "Lower spinal centers", "f4dcb6", 3.52, 5.6, 0.77),
]


def background(source, region):
    # Only the 345 changed tissue labels are needed from the local thigh control.
    raw = Path(__file__).with_name("thigh_context.json").read_bytes()
    if digest(raw) != "f34d97a14bd8ff1eca46ec1e07edca4db8fa09e18c0b7506c8ab70bb515e5183":
        raise ValueError("Thigh context differs from its registered control")
    context = read(raw)
    stem = region["volumeStem"]
    data = source.read(stem + ".bin")
    if digest(data) != context["source"]:
        raise ValueError("Unexpected thigh background")
    labels = np.frombuffer(data, "u1")[3::4].copy()
    for cell, expected, label in context["cells"]:
        if labels[cell] != expected:
            raise ValueError("Unexpected tissue at thigh boundary")
        labels[cell] = label
    return region, labels.reshape(region["dims"][::-1])


def coarse_mask(raster, bundle, region, roles):
    mask = np.zeros(region["dims"][::-1], bool)
    found = set()
    for m in region["displayMeshes"]:
        if m["role"] in roles:
            v, f = unpack(bundle.read(m["path"]), m["path"])
            mask |= raster.mask(
                v, f, np.array(region["origin"]), np.array(region["spacing"]), region["dims"]
            )
            found.add(m["role"])
    if found != roles:
        raise ValueError("Missing coarse anatomy")
    return mask


def project(grid, region, mask):
    transform = grid.basis * grid.pitch / np.array(region["spacing"])[:, None]
    shift = (grid.low @ grid.basis.T + grid.center - region["origin"]) / region["spacing"]
    return nd.affine_transform(
        mask.T, transform, offset=shift, output_shape=tuple(grid.dims), order=0
    )


def coarse_support(grid, bundle, region, roles):
    return project(grid, region, coarse_mask(grid.raster, bundle, region, roles))


def layer(name, labels, grid, tissues):
    # Store each material once. The renderer checks the digest after expanding to RGBA.
    table = np.zeros((256, 4), "u1")
    for t in tissues:
        i = t["id"]
        if not 37 <= i <= 255 or table[i, 3]:
            raise ValueError("Reserved or duplicate material")
        table[i] = [round(min(t["impedance"] - 1, 2.55) * 100), 255, round(255 * t["scatter"]), i]
    if np.any(table[labels, 3] != labels):
        raise ValueError("Material missing from palette")
    payload = zlib.compress(table.tobytes() + labels.T.tobytes())
    info = dict(
        id=name,
        path=MID + "/" + name + ".detail.bin",
        encoding="labels-deflate",
        sha256=digest(table[labels.T].tobytes()),
        tissues=tissues,
        **grid.meta,
    )
    return info, payload


def pelvic(grid, source, region):
    fetus = grid.sample("bio-fetus")
    vessels, bladder, spine, ilia = (grid.sample(n) for n in (UA, BLADDER, "spinal-centers", ILIAC))
    anatomy = vessels | bladder | spine | ilia
    if (anatomy & ~fetus).any() or (vessels & bladder).any():
        raise ValueError("Unexpected pelvic overlap or escape")
    stale = coarse_support(grid, source, region, {UA, BLADDER, "bio-spine"})
    labels = grid.data
    labels[nd.maximum_filter(anatomy | stale, size=9) & fetus] = 88
    labels[nd.binary_dilation(bladder, iterations=2) & fetus] = 89
    labels[nd.binary_dilation(vessels, iterations=2) & fetus] = 91
    labels[bladder] = 90
    labels[vessels] = 92
    labels[ilia] = 93
    labels[spine] = 94
    # Transparent cells delegate to the thigh or to the original regional tissue.
    for name in [
        "bio-normal-femur",
        "proximal-femoral-cartilage",
        "distal-femoral-cartilage",
        "wall-kidneys",
    ]:
        points, _ = grid.local(name)
        if (points.max(0) < grid.low).any() or (
            points.min(0) > grid.low + grid.dims * grid.pitch
        ).any():
            continue
        mask = grid.sample(name)
        if (mask & anatomy).any():
            raise ValueError("Pelvic conflict with " + name)
        labels[nd.maximum_filter(mask, size=5) & (labels == 88)] = 0
    labels[grid.sample("thigh-muscle") & (labels == 88) & ~stale] = 0
    return layer("mid-pelvis", labels, grid, PELVIS)


def terminals(grid, labels, source, region, tissues):
    """Restore the medium under old coarse arteries, then paint the two revised terminals."""
    old = coarse_support(grid, source, region, {UA})
    arterial = grid.sample(UA)
    vein = grid.sample("wall-umbilical-vein")
    cord = grid.sample(CORD)
    wall = nd.binary_dilation(arterial, iterations=2) & ~arterial
    if (arterial & vein).any():
        raise ValueError("Arteries cross the vein")
    tissues.extend(
        [
            dict(PELVIS[3], id=97),
            dict(PELVIS[4], id=98),
            tissue(99, "Cord stroma", "bd8f7f", 1.59, 0.54, 0.39),
        ]
    )
    # Restrict old-cell restoration to the artery bed. The issued protection
    # under the vein and its two-cell boundary must survive the transition.
    old &= ~nd.binary_dilation(vein, iterations=2)
    support = old | arterial | wall
    restore = support & ~vein
    labels[restore] = grid.data[restore]
    labels[support & cord & ~vein] = 99
    labels[wall & ~vein] = 97
    labels[arterial] = 98


def upper_chest(grid, tissues):
    tissues.extend(
        [
            tissue(87, "Thymic tissue", "9f716b", 1.558, 0.51, 0.228),
            tissue(95, "Upper mediastinal tissue", "ca9983", 1.68, 0.59, 0.60),
            tissue(96, "Apical pleura", "cba99a", 1.77, 0.62, 0.74),
        ]
    )
    labels = grid.data
    labels[grid.sample(THYMUS)] = 87
    z = (grid.low[2] + np.arange(grid.dims[2]) * grid.pitch)[None, None, :]
    labels[(z >= 60.05) & np.isin(labels, [67, 86])] = 85
    sleeve = nd.binary_dilation(np.isin(labels, [73, 74, 75, 85, 77]), iterations=5)
    pleura = nd.binary_dilation(labels == 65, iterations=1)
    space = (z >= 57) & (labels == 60)
    labels[space & sleeve] = 95
    labels[space & pleura] = 96


def rebuild(source, region, raster):
    """Retain the issued region as the coordinate reference through all replacements."""
    original = source.regions[MID]
    base = background(source, original)
    kept = coarse_mask(raster, source, original, PROTECTED)
    replacements = fitted_surfaces(extended=True)
    meshes = {name: unpack(data, name) for name, data in replacements.items()}
    for m in original["displayMeshes"]:
        if m["role"] in (BLADDER, CORD):
            meshes[m["role"]] = unpack(source.read(m["path"]), m["path"])
    display = [dict(m) for m in original["displayMeshes"]]
    writes = {}
    volumes = []
    for group, pitch in [("mid-thigh", 0.15), ("mid-chest", 0.20)]:
        scene, raw = load_scene(group, corrected=True)
        # The shared envelope is already visible on the issued grid. Replace its
        # geometry in place even though neither detail layer draws a second copy.
        replacements["bio-fetus"] = raw["bio-fetus"]
        for role, data in raw.items():
            meshes[role] = unpack(replacements.get(role, data), role)
        tissues = [
            {k: t[k] for k in ("id", "name", "impedance", "attenuation", "scatter", "color")}
            for t in scene["tissues"]
        ]
        colors = {t["id"]: t["color"] for t in tissues}
        parts = [p for p in scene["parts"].values() if p["draw"]]
        hidden = {k for part in parts for k in [part["role"], *part["replaces"]]}
        display = [m for m in display if m["role"] not in hidden]
        for part in parts:
            role = part["role"]
            display.append(dict(role=role, color=colors[part["material"]]))
            replacements.setdefault(role, raw[role])

        grid = Grid(group, scene, meshes, pitch, raster)
        if group == "mid-thigh":
            thigh(grid, base)
        else:
            chest(grid, scene)
            upper_chest(grid, tissues)
        labels = grid.data.copy()
        keep = project(grid, original, kept)
        if np.isin(labels[keep], [40, 41, 42, 67, 68, 69, 77, 78]).any():
            raise ValueError("Protected anatomy crosses a task-critical detail")
        labels[keep] = 0
        if group == "mid-chest":
            terminals(grid, labels, source, original, tissues)
        volumes.append(layer(group, labels, grid, tissues))

    # The shared cell center at 1.15 mm belongs to the pelvic field, painted last.
    pelvis = Grid(
        "mid-pelvis", scene, meshes, 0.20, raster, bounds=([-18.5, -19.55, -24.25], [186, 188, 128])
    )
    last = pelvis.low + (pelvis.dims - 1) * pelvis.pitch
    offset = (pelvis.low[:2] - grid.low[:2]) / grid.pitch
    if (
        not np.allclose(last[2], grid.low[2], atol=1e-10, rtol=0)
        or not np.allclose(offset, np.rint(offset), atol=1e-10, rtol=0)
        or grid.pitch != pelvis.pitch
        or not np.array_equal(grid.basis, pelvis.basis)
        or not np.array_equal(grid.center, pelvis.center)
    ):
        raise ValueError("Unregistered pelvic overlap")
    volumes.append(pelvic(pelvis, source, original))
    region["details"] = [d for d, _ in volumes]
    writes.update({d["path"]: payload for d, payload in volumes})
    for role, color in [(ILIAC, "#edd8b7"), (THYMUS, "#9f716b")]:
        display.append(dict(role=role, color=color))
    for item in display:
        if item["role"] in replacements:
            raw = replacements.pop(item["role"])
            path = MID + "/meshes/" + digest(raw)[:16] + ".mesh"
            writes[path] = raw
            item["path"] = path
    if replacements.keys() != HIDDEN:
        raise ValueError("Missing display part or visible selector")
    region["displayMeshes"] = display
    return writes


if __name__ == "__main__":
    from copy import deepcopy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    source = RegionalBundle(parser.parse_args().bundle)
    region = deepcopy(source.regions[MID])
    for name, data in rebuild(source, region, Raster()).items():
        print(digest(data), name)
