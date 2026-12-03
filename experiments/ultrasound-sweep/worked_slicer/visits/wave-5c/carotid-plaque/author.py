"""Bind the saved plaque teaching stations to the governed Z-Anatomy duplex frame."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from build_study import unit
from carotid_base import (
    MANIFEST,
    NORMAL_CHAPTER_IDS,
    REPO,
    STUDY,
    WORKED,
    CarotidSources,
    identity,
    waveform,
)
from worked_slicer.carotid_runtime import ratio_plan
from worked_slicer.compact import encoded

VISIT = "carotid-plaque"
HERE = Path(__file__).resolve().parent
OWNER = REPO / "models/carotid_plaque_z_anatomy"
RECORD = OWNER / "asset.record.json"
RECIPE = importlib.util.spec_from_file_location("plaque_recipe", OWNER / "rebuild.py")
assert RECIPE and RECIPE.loader
plaque = importlib.util.module_from_spec(RECIPE)
RECIPE.loader.exec_module(plaque)

WALL = "right-ica-wall"
LUMEN = "residual-lumen"
DEPOSIT = "posterior-plaque"
STENOSIS = (WALL, LUMEN, DEPOSIT)
BEFORE = 1490.15
BEYOND = 1502.25
FOCAL_STATIONS = {
    "right-before": (BEFORE, 94, 27, 56, 1.2, "Before the stenosis"),
    "right-jet": (plaque.PEAK_Z, 207, 67, 58, 1.2, "At the proximal ICA stenosis"),
    "right-beyond": (BEYOND, 122, 39, 58, 2.8, "Just beyond the stenosis"),
}
ORDER = tuple(
    chapter
    for base in NORMAL_CHAPTER_IDS
    for chapter in (
        ("right-transverse", "right-distal-lumen")
        if base == "right-transverse"
        else tuple(FOCAL_STATIONS)
        if base == "right-proximal-ica"
        else (base,)
    )
)


def pose_at(source, target, width, beam, field_width):
    contact = source.seat(target, beam)
    depth = float((target - contact) @ beam)
    if not 1 < depth < 80:
        raise ValueError("The atlas skin does not seat the requested right ICA window")
    return {
        "contact": contact.tolist(),
        "width": width.tolist(),
        "beam": beam.tolist(),
        "fieldWidthMm": field_width,
        "fieldDepthMm": max(38.0, depth + 9.0),
    }


def target_at(mesh, z, x=None):
    cut = plaque.section(mesh, z)
    if x is None:
        x = plaque.center_x(cut)
    posterior, anterior = plaque.chord(cut, x)
    return np.array([x, (posterior + anterior) / 2, z])


def mark(part, key, title, pose, point):
    offset = float((point - pose["contact"]) @ pose["width"])
    return {"id": key, "label": title, "part": part, "axis": "depth", "atMm": offset}


def registered_parts(source):
    record = load_recipe_asset(RECORD)
    affected = plaque.build(source.references["right-ica"])
    wall = source.part("right-ica") | {
        "id": WALL,
        "file": f"{WALL}.mesh",
        "label": "Right ICA outer wall",
        "tissue": "wall",
        "opacity": 0.3,
        "color": "#b97a57",
        "tint": [185, 122, 87],
    }
    source.register(wall, source.paths["right-ica"], source.references["right-ica"])
    labels = {
        LUMEN: ("Right ICA residual lumen", "lumen", "#5692ca", 0.68, [105, 158, 219]),
        DEPOSIT: ("Eccentric posterior plaque", "wall", "#ddba74", 0.88, [240, 205, 133]),
    }
    for row in record["revisions"][0]["exports"]:
        key = row["id"]
        label, tissue, color, opacity, tint = labels[key]
        ref = {
            "record": str(RECORD.relative_to(REPO)),
            "asset": record["assetId"],
            "revision": "r01",
            "export": key,
        }
        source.register(
            {
                "id": key,
                "label": label,
                "tissue": tissue,
                "displayOnly": False,
                "ref": ref,
                "file": f"{key}.mesh",
                "color": color,
                "opacity": opacity,
                "tint": tint,
                **{field: row[field] for field in ("bytes", "sha256")},
            },
            REPO / row["path"],
            plaque.decode(affected[key]),
        )


def plaque_chapter(source, key):
    wall = source.references[WALL]
    lumen = source.references[LUMEN]
    short = f"{VISIT}-right-short.svg"
    gray = f"{VISIT}-right-gray.svg"
    beam = np.array([0.0, -1.0, 0.0])
    transverse = np.array([-1.0, 0.0, 0.0])
    peak = target_at(lumen, plaque.PEAK_Z, target_at(wall, plaque.PEAK_Z)[0])
    reference = target_at(wall, plaque.DISTAL_REFERENCE_Z)
    if key == "right-transverse":
        base, meta = source.normal_chapter(key, visit=VISIT)
        pose = pose_at(source, peak, transverse, beam, 28.0)
        chapter = source.chapter(
            key,
            base["title"],
            short,
            pose,
            [*STENOSIS, "right-eca"],
            "Locate the focal posterior plaque and measure the remaining right ICA AP flow channel.",
        )
        chapter["marks"] = [mark(LUMEN, "residual-ap", "Residual lumen", pose, peak)]
        source.transverse_timeline(chapter, "right")
        return chapter, {**meta, "reference": "modeled residual apex", "axialZMm": plaque.PEAK_Z}
    if key == "right-distal-lumen":
        pose = pose_at(source, reference, transverse, beam, 28.0)
        chapter = source.chapter(
            key,
            "Right · unaffected ICA just distal to plaque",
            short,
            pose,
            ["right-ica"],
            "Measure the unaffected diameter just beyond the modeled lesion. The farther cervical spectral gate has its own window.",
        )
        chapter["marks"] = [
            mark("right-ica", "distal-reference-ap", "Distal reference lumen", pose, reference)
        ]
        return chapter, {
            "reference": "unaffected artery just beyond the plaque",
            "axialZMm": plaque.DISTAL_REFERENCE_Z,
        }
    if key == "right-bifurcation-gray":
        base, meta = source.normal_chapter(key, visit=VISIT)
        chapter = source.chapter(
            key,
            base["title"],
            gray,
            base["pose"],
            ["right-cca", "right-eca", WALL, LUMEN],
            "Follow the common trunk into both daughters and inspect the proximal ICA wall.",
        )
        chapter["parts"].insert(4, DEPOSIT)
        return chapter, meta
    if key == "right-ica-gray":
        axis = reference - peak
        axis[1] = 0
        pose = pose_at(source, (peak + reference) / 2, unit(axis), beam, 34.0)
        chapter = source.chapter(
            key,
            "Right · ICA long-axis grayscale",
            gray,
            pose,
            list(STENOSIS),
            "Confirm the posterior deposit, continuous residual lumen, and unaffected local diameter in the same long-axis cut.",
        )
        chapter["marks"] = [
            mark(LUMEN, "residual-ap", "Residual lumen", pose, peak),
            mark(LUMEN, "distal-reference-ap", "Distal reference lumen", pose, reference),
        ]
        return chapter, {
            "reference": "longitudinal cut through both transverse caliper lines",
            "axialAnchorZMm": [plaque.PEAK_Z, plaque.DISTAL_REFERENCE_Z],
        }
    return focused_doppler(source, key, lumen)


def focused_doppler(source, key, lumen):
    color_only = key == "right-color"
    location, psv, edv, degrees, length, title = FOCAL_STATIONS["right-jet" if color_only else key]
    target = target_at(lumen, location)
    low, high = (target_at(lumen, z) for z in (location - 0.55, location + 0.55))
    tangent = unit(high - low)
    # Keep the jet/color plane through the deposit while preserving a seated probe and 58° gate.
    azimuth = np.deg2rad(30.0 if key in ("right-jet", "right-color") else 50.0)
    toward = np.array([-np.sin(azimuth), -np.cos(azimuth), 0.0])
    inward = unit(toward - (toward @ tangent) * tangent)
    angle = np.deg2rad(degrees)
    beam = inward * np.sin(angle) - tangent * np.cos(angle)
    pose = pose_at(source, target, unit(tangent - (tangent @ beam) * beam), beam, 28.0)
    if color_only:
        title = "long-axis color Doppler"
        view = f"{VISIT}-right-color.svg"
        observation = "Inspect direction in the narrowed flow channel. This acquisition displays color without a PW measurement."
    else:
        title += " · PW Doppler"
        view = f"{VISIT}-right-triplet.svg"
        observation = "Read the modeled waveform from the centered longitudinal gate at the named plaque landmark."
    chapter = source.chapter(key, f"Right · {title}", view, pose, [WALL, LUMEN], observation)
    chapter["parts"].insert(2, DEPOSIT)
    if key in ("right-color", "right-jet"):
        chapter["requiredParts"].append(DEPOSIT)
    chapter["doppler"] = {
        "lumen": LUMEN,
        "plaque": DEPOSIT,
        "gateVoxel": target.tolist(),
        "centerlineVoxel": [low.tolist(), high.tolist()],
        "lengthMm": length,
        "colorOnly": color_only,
        "frequencyMHz": 5,
        "prfHz": 18000,
        "colorHalfSizeMm": [12, 7],
        "station": {
            "side": "right",
            "segment": "ica-" + key.removeprefix("right-"),
            "waveform": waveform(psv, edv),
            "physiologicalDirection": "cranial",
        },
    }
    return chapter, {
        "reference": "centered residual-lumen landmark",
        "axialZMm": location,
        "legacyPSVEDVAngle": [psv, edv, degrees],
    }


def author(output, destination):
    source = CarotidSources()
    registered_parts(source)
    authored = set(FOCAL_STATIONS) | {
        "right-color",
        "right-transverse",
        "right-distal-lumen",
        "right-ica-gray",
        "right-bifurcation-gray",
    }
    chapters, references = [], {}
    for key in ORDER:
        chapter, reference = (
            plaque_chapter(source, key)
            if key in authored
            else source.normal_chapter(key, visit=VISIT)
        )
        chapters.append(chapter)
        references[key] = reference
    output.mkdir(exist_ok=True, parents=True)
    evidence = source.verify(chapters, references, output)
    path = output / "accuracy.json"
    path.write_bytes(encoded(evidence))
    if not evidence["pass"]:
        failures = [key for key, row in evidence["chapters"].items() if not row["pass"]]
        raise ValueError(f"Independent checks failed: {failures}. See {path}")

    ordinary = json.loads((STUDY / "cases/vascular/cases.json").read_bytes())
    record = next(row for row in ordinary if row["id"] == VISIT)
    record["workedSlicer"] = {
        "mediaRoot": "wave5c-carotid-plaque/",
        "runtimeSource": "wave5c-z-anatomy-right-ica-plaque",
        "coordinates": {"voxelMm": 1, "rasMmFromVoxel": np.eye(4, dtype=int).tolist()},
        "material": {"mode": "authored-background"},
        "parts": source.parts_for(chapters),
        "chapters": chapters,
        "dopplerRatios": ratio_plan(record),
        "reportSummary": {
            "requires": ["right-transverse", "right-distal-lumen", "right-ica-gray"],
            "unavailable": "The modeled stenosis estimate is unavailable while a required right ICA section is missing.",
        },
    }
    modeled = [chapter["id"] for chapter in chapters if "doppler" in chapter]
    visit = {
        "version": 2,
        "baselineManifest": MANIFEST,
        "workedReceiptSha256": WORKED,
        "owner": "vascular",
        "familyTitle": "Vascular",
        "standaloneSweep": "carotid-right",
        "record": record,
        "media": {},
        "modules": {},
        "approvedExceptions": {},
        "evidence": {"accuracy": {"path": f"{VISIT}/{path.name}", **identity(path.read_bytes())}},
        "proposedExceptions": [
            {
                "category": "signal-measurement",
                "chapters": modeled,
                "decision": "proposed",
                "evidence": "accuracy",
                "scope": "Signed color and authored PW envelopes in the active visible arterial lumen. Color-only chapters withhold spectral measurements.",
            },
            {
                "category": "procedural-motion",
                "chapters": modeled,
                "decision": "proposed",
                "evidence": "accuracy",
                "scope": "Illustrative directional flow and waveform phase bound to the saved registered section.",
            },
        ],
        "verification": {
            "accuracy": "accuracy",
            "missingMesh": [
                {"affected": "right-jet", "healthy": "right-distal-lumen", "part": DEPOSIT}
            ],
        },
    }
    destination.write_bytes(encoded(visit))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Fresh batch carotid-plaque evidence directory")
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    args = parser.parse_args()
    author(args.bundle, args.visit)


if __name__ == "__main__":
    main()
