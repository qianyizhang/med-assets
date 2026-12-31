"""Reconstruct only the normal donor assemblies from the pinned local regional recipe."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from med_assets.artifacts import repo_file
from med_assets.ultrasound.ledger import digest, read
from sites.workbench.validation.bake_regional_volumes import unpack

RECIPE = "ec617a2244165cb33923d14f1222c2ba52553f6696802f0ef9f3a24f2f77f38d"
MID = "pregnancy-mid"
LATE = "pregnancy-late"
FIRST = "pregnancy-first"
NEURAL = (
    "bio-ventricles",
    "bio-choroid",
    "bio-falx",
    "bio-cerebellum",
    "bio-cisterna-magna",
    "bio-normal-cavum",
    "bio-normal-thalami",
)
ORBITS = "bio-orbits"
CORD = "wall-native-cord"


def fitted(name, item):
    part, points, triangles = item
    if name in NEURAL:
        # Shared 90% intracranial placement about the stage vault in maternal mm.
        pivot = np.array([72.0, 34.0, 125.0])
        points = pivot + 0.9 * (points - pivot)
    elif name == ORBITS:
        pivot = 0.5 * (points.max(0) + points.min(0))
        points = pivot + 0.9 * (points - pivot) - [0.0, 2.0, 0.0]
    elif name == "umbilical-vein":
        # Taper the late port's terminal displacement to zero before the
        # intra-abdominal course. Retain its join within the cord.
        points = points.copy()
        points[:, 1] -= 1.5 * np.clip((points[:, 1] - 65) / 20, 0, 1)
    elif name == CORD:
        # Pose the posterior and inferior free turns away from the spine and
        # limb. Keep both attachments fixed and preserve triangle connectivity.
        points = points.copy()
        y, z = points[:, 1], points[:, 2]
        y -= 3 * np.clip((32 - y) / 11, 0, 1) * np.clip((y - 7) / 6, 0, 1)
        z -= 3 * np.clip((87 - z) / 11, 0, 1)
    return part, np.asarray(points, dtype="<f4"), triangles


def assemble(region, groups):
    """Select one normal donor per structure and leave the disease fields isolated."""
    base = groups[None]
    if region == FIRST:
        # Reconcile the independent crown taper with the posterior skin.
        part, points, faces = base["calvarium"]
        center = 0.5 * (points.min(0) + points.max(0))
        skull = center + 0.925 * (points - center) - [0.0, 0.0, 0.5]
        return {
            **base,
            **groups["retained-before"],
            "calvarium": (part, skull.astype("<f4"), faces),
        }
    if region == LATE:
        return {
            k: fitted(k, v) for k, v in base.items() if k not in ("head", "intracranial-tissue")
        }
    if region != MID:
        raise ValueError(f"Unknown fetal stage {region}")
    all_parts = {
        **base,
        **groups["biometry-head"],
        **groups["ventricular-plane"],
        **groups["posterior-fossa"],
        **groups["fetal-thorax"],
        **groups["retained-spine"],
    }
    for names in (
        ("bio-fetus", "wall-fetus", "thorax-fetus"),
        ("bio-spine", "thorax-spine"),
        ("amniotic-cavity", "wall-amniotic-cavity"),
        ("uterus", "wall-uterus"),
    ):
        donor = all_parts[names[0]]
        for alias in names[1:]:
            other = all_parts.pop(alias)
            if not all(np.array_equal(donor[i], other[i]) for i in (1, 2)):
                raise ValueError(f"Incompatible gestational donors: {names}")
    for name in (
        "bio-normal-head",
        "bio-normal-intracranial-tissue",
        "bio-normal-falx",
        "bio-normal-stomach",
        "bio-normal-umbilical-vein",
    ):
        del all_parts[name]
    for name in (*NEURAL, ORBITS, CORD):
        all_parts[name] = fitted(name, all_parts[name])
    return all_parts


def recipe_bytes(root):
    raw = repo_file(root, "recipe.json").read_bytes()
    if digest(raw) != RECIPE:
        raise ValueError("Regional recipe drift")
    return raw


def recipe(root):
    return read(recipe_bytes(root))["groups"]


def pose_for(row):
    pose = dict(row["sourcePose"])
    pose["contact"] = (np.array(pose["contact"]) * row["unit"] + row.get("translation", 0)).tolist()
    beam = np.asarray(pose["beam"], dtype=float)
    beam /= np.linalg.norm(beam)
    width = np.asarray(pose["width"], dtype=float)
    width -= np.dot(width, beam) * beam
    pose.update(beam=beam.tolist(), width=(width / np.linalg.norm(width)).tolist())
    return pose


def group_for(row):
    name = row["id"]
    if name in ("pregnancy-first-normal--nt", "pregnancy-first-normal--first-spine"):
        return "retained-before"
    if row["regionId"] == MID:
        if any(p["id"] == "thorax-fetus" for p in row["parts"]):
            return "fetal-thorax"
        return {
            "biometry-head": "biometry-head",
            "posterior-fossa": "posterior-fossa",
            "transventricular": "ventricular-plane",
            "long-spine": "retained-spine",
        }.get(name.split("--")[-1])
    return None


def native_parts(root, rows):
    """Use the same first occurrence of each part per group for both replay and copying."""
    seen = set()
    for row in rows:
        if "-abnormal--" in row["id"]:
            continue
        group = group_for(row)
        for part in row["parts"]:
            name = part["id"]
            if (group, name) in seen or name in {"bio-normal-abdomen", "abdomen", "fitted-skin"}:
                continue
            seen.add((group, name))
            raw = repo_file(root, part["file"]).read_bytes()
            if digest(raw) != part["sourceSha256"] or part.get("meshToVoxel"):
                raise ValueError(f"Different native input for {name}")
            yield group, part, row["unit"], raw


def collect(root, rows):
    groups = {None: {}}
    for group, part, unit, raw in native_parts(root, rows):
        name = part["id"]
        points, faces = unpack(raw, name)
        groups.setdefault(group, {})[name] = (part, np.asarray(points * unit, "<f4"), faces)
    return groups


def prepare(source, output):
    """Copy the pinned recipe and just the meshes used by the pregnancy checks."""
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Choose a new directory outside the original recipe")
    raw = recipe_bytes(source)
    rows = read(raw)["groups"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "inputs"
        staged.mkdir(mode=0o700)
        (staged / "recipe.json").write_bytes(raw)
        copied = set()
        for age in (FIRST, MID, LATE):
            for _, part, _, data in native_parts(source, rows[age]):
                name = part["file"]
                if name in copied:
                    continue
                target = repo_file(staged, name, exists=False)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                copied.add(name)
        if output.exists() or output.is_symlink():
            raise ValueError("Destination appeared during preparation")
        staged.rename(output)
    return len(copied)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=prepare.__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("Prepared one private recipe and", prepare(args.source, args.output), "mesh files")
