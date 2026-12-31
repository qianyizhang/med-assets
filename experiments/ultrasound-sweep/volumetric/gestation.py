"""Rebuild the early and late fields with only the registered replacement in each."""

import argparse
from pathlib import Path

import numpy as np
import trimesh
from scipy import ndimage

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound.ledger import digest, encode, read
from models.pregnancy_first_normal_worked import spinal_echoes
from models.pregnancy_late_ultrasound import maternal_bladder
from sites.workbench.validation.bake_regional_volumes import packed, unpack
from sites.workbench.validation.raster import Raster
from sites.workbench.volumetric import RegionalBundle

ROOT = Path(__file__).resolve().parents[3]
RECIPES = {
    "pregnancy-first": (spinal_echoes, "spinal-fit-r01"),
    "pregnancy-late": (maternal_bladder, "bladder-fit-r01"),
}
# Each tuple specifies the issued acoustic material and its paint priority.
# Stable volume order breaks ties, with smaller structures painted last.
LAYERS = {
    "uterus": (3, -8),
    "amniotic-cavity": (11, -7),
    "amniotic-fluid": (11, -7),
    "placenta": (24, -6),
    "fetus": (23, -5),
    "vault-interior": (26, -3),
    "amnion-window": (13, -2),
    "falx": (28, -1),
    "posterior-skin": (13, -1),
    "choroid-plexus": (13, 0),
    "stomach": (11, 0),
    "fetal-bladder": (11, 0),
    "maternal-bladder": (11, 0),
    "umbilical-cord": (13, 0),
    "right-arm": (23, 0),
    "cervical-canal": (13, 0),
    "nasal-bone": (9, 0),
    "spinal-echoes": (9, 0),
    "cord": (23, 0),
    "thalami": (29, 0),
    "umbilical-vein": (12, 0),
    "femur": (9, 0),
    "cavum": (11, 1),
    "nt-fluid": (11, 1),
    "calvarium": (27, 2),
}


def _verified_mesh(family, raster, original):
    recipe, revision = RECIPES[family]
    package = Path(recipe.__file__).parent
    owner = load_recipe_asset(package / "asset.record.json")
    rev = next(r for r in owner["revisions"] if r["revisionId"] == revision)
    [role] = rev["partIds"]
    [output] = rev["exports"]
    scale = rev["frame"]["millimetresPerUnit"]
    if scale != 1.5 or rev["recipe"] != Path(recipe.__file__).name:
        raise ValueError("Changed scene scale or recipe")
    sources = {s["sourceId"]: s for s in owner["sources"]}
    inputs = {}
    for key in rev["sourceIds"]:
        claim = sources[key]
        name = claim["ref"]["export"]
        raw = verify_bytes(repo_file(ROOT, claim["path"]).read_bytes(), claim)
        points, faces = unpack(raw, name)
        inputs[name] = (points * scale, faces)
        if original is not None and packed(*inputs[name]) != original[name]:
            raise ValueError(f"Regional placement differs from owner {name}")
    points, faces = recipe.build(inputs, raster)
    data = packed(points / scale, faces)
    if role not in inputs or data != verify_bytes(
        repo_file(ROOT, output["path"]).read_bytes(), output
    ):
        raise ValueError(f"Rebuilt mesh differs from owner {role}")
    points, faces = unpack(data, role)
    if not trimesh.Trimesh(points, faces, process=False).is_volume:
        raise ValueError(f"Open or inverted candidate {role}")
    return role, data, packed(points * scale, faces)


def verify_recipe(family):
    """Replay the owner export alone without requiring the full installed volume."""
    role, raw, _ = _verified_mesh(family, Raster(), None)
    print(role, digest(raw))


def vault_interior(skull, fetus):
    """Require opposing vault cells on two axes to allow an open skull base."""
    if not skull.any() or np.any(skull & ~fetus):
        raise ValueError("Missing or extruding native calvarium")
    votes = np.zeros(skull.shape, "u1")
    for axis in range(3):
        front = np.maximum.accumulate(skull, axis=axis)
        back = np.flip(np.maximum.accumulate(np.flip(skull, axis), axis=axis), axis=axis)
        votes += front & back
    return (votes >= 2) & ~skull & fetus


def materials(meshes, meta, raster, layers=LAYERS):
    parts = {k: unpack(raw, k) for k, raw in meshes.items()}
    grid = np.array(meta["origin"]), np.array(meta["spacing"]), meta["dims"]
    body, skin = raster.mask(*parts.pop("torso"), *grid, surface=True)
    masks = {}
    for role in sorted(parts, key=lambda k: -np.prod(np.ptp(parts[k][0], axis=0))):
        masks[role] = raster.mask(*parts[role], *grid)
    if "maternal-bladder" in masks:
        masks["vault-interior"] = vault_interior(masks["calvarium"], masks["fetus"])
    if "bio-calvarium" in masks:
        masks["vault-interior"] = vault_interior(masks["bio-calvarium"], masks["bio-fetus"])
    labels = body.astype("u1")
    for role in sorted(masks, key=lambda k: layers[k][1]):
        labels[masks[role] & body] = layers[role][0]
    labels[skin] = 19
    return labels


def field(meshes, meta, raster):
    labels = materials(meshes, meta, raster)
    properties = np.zeros((256, 3), np.float32)
    for t in meta["tissues"]:
        properties[t["id"]] = [t["impedance"], t["attenuation"], t["scatter"]]
    z, a, sc = properties[labels].transpose(3, 0, 1, 2)
    rng = np.random.default_rng(708)
    noise = ndimage.gaussian_filter(rng.standard_normal(labels.shape, dtype="f4"), (0.8, 1.1, 2.6))
    sc *= np.clip(1 + 0.14 * noise / max(0.001, noise.std()), 0.48, 1.55)
    raw = np.empty((*labels.shape, 4), "u1")
    raw[..., 0] = np.rint(np.interp(z, meta["impedanceLut"], np.arange(256)))
    raw[..., 1] = np.rint(np.interp(a, meta["attenuationLut"], np.arange(256)))
    raw[..., 2] = np.rint(np.clip(sc, 0, 1) * 255)
    raw[..., 3] = labels
    return raw.tobytes()


def rebuild(source, region, raster):
    """Verify the unmodified control before replacing the selected mesh and field."""
    family, stem = region["id"], region["volumeStem"]
    meta = read(source.read(stem + ".json"))
    original = {m["role"]: source.read(m["path"]) for m in region["displayMeshes"]}
    role, _, data = _verified_mesh(family, raster, original)
    control = field(original, meta, raster)
    if control != source.read(stem + ".bin") or meta["sha256"] != digest(control):
        raise ValueError(f"Native control differs for {family}")
    current = field({**original, role: data}, meta, raster)
    meta["sha256"] = digest(current)
    path = f"{family}/meshes/{digest(data)[:16]}.mesh"
    [part] = [m for m in region["displayMeshes"] if m["role"] == role]
    part["path"] = path
    return {path: data, stem + ".bin": current, stem + ".json": encode(meta)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    source = RegionalBundle(parser.parse_args().bundle)
    raster = Raster()
    for family in RECIPES:
        for name, data in rebuild(source, source.regions[family], raster).items():
            print(digest(data), name)
