"""Reconstruct only the normal donor assemblies from the pinned local regional recipe."""

import numpy as np
from bake_regional_volumes import unpack

from med_assets.artifacts import repo_file
from med_assets.ultrasound.qualification.ledger import digest, read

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


def recipe(root):
    raw = repo_file(root, "recipe.json").read_bytes()
    if digest(raw) != RECIPE:
        raise ValueError("Regional recipe drift")
    return read(raw)["groups"]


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


def collect(root, rows):
    groups = {None: {}}
    for row in rows:
        if "-abnormal--" in row["id"]:
            continue
        parts = groups.setdefault(group_for(row), {})
        for part in row["parts"]:
            name = part["id"]
            if name in parts or name in {"bio-normal-abdomen", "abdomen", "fitted-skin"}:
                continue
            raw = repo_file(root, part["file"]).read_bytes()
            if digest(raw) != part["sourceSha256"] or part.get("meshToVoxel"):
                raise ValueError(f"Different native input for {name}")
            points, faces = unpack(raw, name)
            parts[name] = (part, np.asarray(points * row["unit"], "<f4"), faces)
    return groups
