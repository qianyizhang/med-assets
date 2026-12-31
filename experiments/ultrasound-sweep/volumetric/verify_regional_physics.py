"""Measure the sealed regional study without writing into either installation."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh
from physics_controls import file_sha, labels, read, registered, sample_labels
from physics_controls import verify as verify_controls
from PIL import Image
from scipy import ndimage
from stage_checks import inspect as inspect_stages

from sites.workbench.validation.bake_regional_volumes import unpack
from sites.workbench.volumetric import RegionalBundle


def consolidation_controls(volume):
    root, regions, presets = volume.root, volume.regions, volume.presets
    # The measured volumes can be correct while a saved view loads a different one.
    # Keep these controls independent of the baker's name-based selection rules.
    for view, region, variant, patch in (
        ("thyroid-normal--thyroid-node-central", "thyroid-neck", None, None),
        ("thyroid-normal--thyroid-node", "thyroid-neck", None, "lateral-node"),
        ("thyroid-nodule-trans", "thyroid-neck", None, "thyroid-nodule"),
        ("thyroid-nodule--thyroid-nodule-long", "thyroid-neck", None, "thyroid-nodule"),
        ("abdomen-survey--abd-right-kidney", "abdomen-s1233", None, None),
        ("abdomen-survey--abd-right-kidney-trans", "abdomen-s1233", None, None),
        ("abdomen-renal-obstruction--renal-right-hydro", "abdomen-s1233", "obstruction", None),
        (
            "abdomen-renal-obstruction--renal-right-hydro-trans",
            "abdomen-s1233",
            "obstruction",
            None,
        ),
        ("aaa-indeterminate--anterior-distal-attempt", "abdomen-s1233", None, None),
    ):
        preset = presets.get(view, {})
        actual = (preset.get("regionId"), preset.get("variantId"), preset.get("patchId"))
        if actual != (region, variant, patch):
            raise ValueError(
                f"Wrong source for {view}: expected {(region, variant, patch)}, got {actual}"
            )

    neck = regions["carotid-neck"]
    plaque = next(p for p in neck["patches"] if p["id"] == "carotid-plaque")
    meta = read(root / (plaque["stem"] + ".json"))
    # Keep interior samples away from disagreement at coarse-grid boundary cells.
    core = ndimage.binary_erosion(labels(root, plaque["stem"]) == 30, iterations=3)
    points = np.argwhere(core)[:, ::-1] * meta["spacing"] + meta["origin"]
    channel = sample_labels(root, neck["volumeStem"], points)
    plaque_binding = all(
        p.get("patchId") == ("carotid-plaque" if p["id"].startswith("carotid-plaque") else None)
        for p in presets.values()
        if p["regionId"] == "carotid-neck"
    )

    mid = regions["pregnancy-mid"]
    core_counts = {}
    variants = {v["id"]: v for v in mid["variants"]}
    for role, view, material in (
        ("bio-orbits", "orbits", 11),
        ("bio-cerebellum", "posterior-fossa", 23),
    ):
        preset = presets["pregnancy-mid-normal--" + view]
        anatomy = variants[preset["variantId"]] if "variantId" in preset else mid
        source = next(m for m in anatomy["displayMeshes"] if m["role"] == role)
        path = root / source["path"]
        vertices, faces = unpack(path.read_bytes(), path)
        counts = []
        for component in trimesh.Trimesh(vertices, faces).split(only_watertight=False):
            interior = 0.5 * (component.vertices + component.center_mass)
            values = sample_labels(root, anatomy["volumeStem"], interior)
            counts.append(
                {"samples": len(values), "matching": int(np.count_nonzero(values == material))}
            )
        core_counts[role] = counts

    aaa = presets["aaa-indeterminate--anterior-distal-attempt"]
    neck_view = presets["thyroid-normal--thyroid-node-central"]

    def section(view, offsets, depths):
        pose = view["pose"]
        xyz = (
            np.array(pose["contact"])
            + np.outer(offsets, pose["width"])[:, None, :]
            + np.outer(depths, pose["beam"])
        )
        return sample_labels(root, regions[view["regionId"]]["volumeStem"], xyz)

    # Between the skin and the distal vessel, along its saved central beam.
    gas = section(aaa, [0], np.arange(10, 90))[0]
    # Superficial transverse field above the thyroid. Count lateral columns with a fat interface.
    neck_field = section(neck_view, np.arange(-15, 16), np.arange(3, 26))
    fat = neck_field == 2
    layered = int(np.count_nonzero(np.any(fat[:, 1:] != fat[:, :-1], axis=1)))

    image_file = root / aaa["capture"]["path"]
    if file_sha(image_file) != aaa["capture"]["sha256"]:
        raise ValueError("Distal aorta control requires the sealed Standard capture")
    with Image.open(image_file) as scan:
        if scan.size != (500, 350):
            raise ValueError("Unexpected aorta capture dimensions")
        gray = np.asarray(scan.convert("L"))
    # Fixed at the reviewed 500 × 350 field, 64–105 mm behind the gas in the central fan.
    center = float(np.median(gray[110:175, 246:255]))
    flank = float(np.median(gray[110:175, 209:222]))
    result = {
        "healthyIcaLumen": int(np.count_nonzero(channel == 12)),
        "plaqueCoreSamples": len(channel),
        "plaqueBindingsCorrect": plaque_binding,
        "cranialCore": core_counts,
        "distalGasPathMm": int(np.count_nonzero(gas == 0)),
        "distalShadowMedian": center,
        "flankMedian": flank,
        "superficialNeckColumnsWithFatInterface": layered,
    }
    fossa_roles = {m["role"] for m in mid["displayMeshes"]}
    head_route = {
        "bio-orbits",
        "bio-calvarium",
        "bio-falx",
        "bio-ventricles",
        "bio-cerebellum",
        "bio-normal-thalami",
    } <= fossa_roles
    checks = {
        "healthy ICA": len(channel) > 0 and np.all(channel == 12) and plaque_binding,
        "cranial survey": (
            len(core_counts["bio-orbits"]) == 2
            and all(c["matching"] == c["samples"] for parts in core_counts.values() for c in parts)
            and core_counts["bio-cerebellum"]
            and head_route
        ),
        "distal aorta": result["distalGasPathMm"] > 0 and center + 10 < flank,
        "superficial neck": layered >= len(neck_field) // 2,
    }
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError(f"Regional consolidation controls failed {failed}: {result}")
    return result


def verify(volume, issued, browser, controls, inputs):
    root, regions = volume.root, volume.regions
    paired = verify_controls(volume, browser, controls)
    regional = consolidation_controls(volume)
    regional["normalAssemblies"] = inspect_stages(volume, issued, inputs)
    thyroid = regions["thyroid-neck"]
    patch = next(row for row in thyroid["patches"] if row["id"] == "lateral-node")
    nodule = next(row for row in thyroid["patches"] if row["id"] == "thyroid-nodule")
    patch_labels = labels(root, patch["stem"])
    thyroid_base = labels(root, thyroid["volumeStem"])
    renal = regions["abdomen-s1233"]
    normal = labels(root, renal["volumeStem"])
    obstructed = labels(
        root, next(row["volumeStem"] for row in renal["variants"] if row["id"] == "obstruction")
    )
    early = labels(root, regions["pregnancy-early"]["volumeStem"])
    findings = {
        "consolidation": regional,
        "thyroid": {
            "baseNodeCortexVoxels": int(np.count_nonzero(thyroid_base == 22)),
            "patchNodeCortexVoxels": int(np.count_nonzero(patch_labels == 22)),
            "patchHilumVoxels": int(np.count_nonzero(patch_labels == 2)),
            "noduleVoxels": int(np.count_nonzero(labels(root, nodule["stem"]) == 17)),
        },
        "renal": {
            "healthyDilatedVoxels": int(np.count_nonzero(normal == 31)),
            "obstructedDilatedVoxels": int(np.count_nonzero(obstructed == 31)),
        },
        "gestationalSacFinalVoxels": int(np.count_nonzero(early == 33)),
        "headContainment": paired["headContainment"],
        "breastControls": paired["breastControls"],
        "rvPhysicalSkinRays": paired["rvPhysicalSkinRays"],
        "sectionWitnesses": Counter(
            "expected-absence"
            if "expectedAbsence" in x["registration"]["landmark"]
            else "unresolved"
            if "unresolved" in x["registration"]["landmark"]
            else "represented"
            for x in volume.presets.values()
        ),
    }
    findings["contactOutsideTolerance"] = paired["contactOutsideTolerance"]
    if (
        findings["thyroid"]["baseNodeCortexVoxels"] != 0
        or min(
            findings["thyroid"][key]
            for key in ("patchNodeCortexVoxels", "patchHilumVoxels", "noduleVoxels")
        )
        == 0
        or findings["renal"]["healthyDilatedVoxels"] != 0
        or findings["renal"]["obstructedDilatedVoxels"] == 0
        or findings["gestationalSacFinalVoxels"] == 0
    ):
        raise ValueError("Anatomy isolation or ordered fluid write failed")
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--bundle", type=Path, required=True, help="Issued v0.2 bundle")
    parser.add_argument("--pairs", type=Path, required=True, help="Matched browser controls")
    parser.add_argument("--controls", type=Path, required=True, help="Private slabs and targets")
    parser.add_argument(
        "--inputs", type=Path, required=True, help="Regional recipe and source meshes"
    )
    parser.add_argument("--cardiac", action="store_true")
    args = parser.parse_args()
    result = verify(
        registered(args.study, cardiac=args.cardiac),
        RegionalBundle(args.bundle),
        args.pairs,
        args.controls,
        args.inputs,
    )
    print(json.dumps(result, indent=2, allow_nan=False))
