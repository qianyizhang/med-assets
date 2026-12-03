"""Build the registered bilateral breast survey and focused left window declarations."""

import argparse
import html
import json
import re
from hashlib import sha256
from pathlib import Path

import numpy as np
from breast_anatomy import AnteriorSurface
from anatomy_pose import posed_vertices
from delivery import decode_mesh

from assetkit.registry import AssetRegistry, ExportRef

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
PACKAGE = "models/breast_ultrasound/asset.record.json"
ASSET = "anatomy:authored:breast-ultrasound"
FAT_ASSET = "anatomy:authored:breast-worked-fat"
FAT_PACKAGE = "models/breast_worked_fat/asset.record.json"
BASELINE = "e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49"
FREEZE = "common/frozen-hra.json"
SCREENING = "breast-supplemental-screening"
LIMITED = "breast-limited"

# Stations stay in the same exact right-supine / left-native HRA subject.
# The lateral limits end before the unqualified axillary-tail gland extension.
BANDS = {
    "right": ((304, 50, 87), (264, 49, 94), (239, 52, 87)),
    "left": ((301, -40, -83), (261, -42, -86), (239, -49, -77)),
}
PARTS = {
    "torso-survey": ("torso-shared-r01", "torso", "Survey torso", "#ae8170", .32, None),
    "torso-focused": ("torso-shared-r01", "torso", "Focused torso", "#ae8170", .32, None),
    "right-survey-fat": ("worked-fat-r02", "right-survey-fat", "Right breast fat", "#e5ce8b", .30, "breast-fat"),
    "left-survey-fat": ("worked-fat-r02", "left-survey-fat", "Left breast fat", "#e5ce8b", .30, "breast-fat"),
    "left-focused-fat": ("worked-fat-r02", "left-focused-fat", "Left breast fat", "#e5ce8b", .30, "breast-fat"),
    "posterior-wall": ("posterior-r01", "chest-wall", "Chest-wall backing", "#9a9598", .44, "muscle"),
    "pectoralis": ("pectoralis-r01", "pectoralis", "Pectoralis", "#b98b86", .58, "muscle"),
    "survey-papilla": ("nipple-survey-r01", "nipple", "Survey papillae", "#a57567", .92, None),
    "focused-papilla": ("r02", "nipple", "Papilla", "#a57567", .94, "nipple"),
    "survey-mantle": ("r01", "fibroglandular-zone", "Modeled right gland mantle", "#ce8273", .65, "gland"),
    "survey-lobes": ("lobes-shared-r01", "mammary-lobes", "HRA lobules · pose", "#ce8273", .34, None),
    "focused-lobes": ("lobes-shared-r01", "mammary-lobes", "HRA lobules · pose", "#ce8273", .34, None),
}


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def claim(path, root):
    data = path.read_bytes()
    return {"path": path.relative_to(root).as_posix(), "bundle": "batch",
            "sha256": sha256(data).hexdigest(), "bytes": len(data)}


def declared_part(part_id):
    revision, export_id, label, color, opacity, tissue = PARTS[part_id]
    asset = FAT_ASSET if revision == "worked-fat-r02" else ASSET
    ref = ExportRef(asset=asset, revision=revision, export=export_id)
    export = REGISTRY.require_export(ref).pin
    return {
        **({"pose": "breast-supine-r01"} if part_id in ("torso-survey", "survey-lobes") else {}),
        "id": part_id, "file": f"{part_id}-{export.sha256[:16]}.mesh",
        "ref": ref.model_dump(), "sha256": export.sha256, "bytes": export.bytes, "label": label,
        "color": color, "opacity": opacity, "displayOnly": tissue is None, "tissue": tissue,
    }


REGISTRY = AssetRegistry.load_records(REPO, [PACKAGE, FAT_PACKAGE])


def mesh_path(part):
    ref = ExportRef.model_validate(part["ref"])
    path = REGISTRY.require_export(ref).local_path
    if path is None:
        raise ValueError(f"Worked replay requires a local mesh for {ref.key}")
    return path


def mesh(part_id):
    part = declared_part(part_id)
    path = mesh_path(part)
    raw = path.read_bytes()
    if len(raw) != part["bytes"] or sha256(raw).hexdigest() != part["sha256"]:
        raise ValueError(f"Wrong governed mesh bytes: {part_id}")
    vertices, triangles = decode_mesh(raw, str(path))
    return posed_vertices(REGISTRY, part, vertices.astype(float)), triangles


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    return vector / np.linalg.norm(vector)


def seat(surface, x, z, lateral, *, width, depth, angular=0, opening=None):
    axis = unit(lateral)
    shoulder_a = surface.contact(x - 4 * axis[0], z - 4 * axis[2])
    shoulder_b = surface.contact(x + 4 * axis[0], z + 4 * axis[2])
    tangent = unit(shoulder_b - shoulder_a)
    inward = np.array([axis[0] * tangent[1], -np.dot(tangent, axis), axis[2] * tangent[1]])
    roll = np.deg2rad(angular)
    width_axis = np.cos(roll) * tangent + np.sin(roll) * inward
    beam = -np.sin(roll) * tangent + np.cos(roll) * inward
    contact = surface.contact(x, z)
    return {
        "contact": contact.tolist(), "width": width_axis.tolist(), "beam": beam.tolist(),
        "fieldWidthMm": width, "fieldDepthMm": depth, "probeWidthMm": opening or min(width, 32),
    }


def frozen_chapters(player, case):
    html_path = player / f"worked/tours/breast/{case}.html"
    original = html_path.read_text()
    matched = re.findall(
        r'<section class="chapter" id="([^"]+)"[^>]+\s+data-view-image="([^"]+)"[^>]*>'
        r'\s*<div><h2>([^<]+)</h2><p>([^<]+)</p>', original,
    )
    if len(matched) != (7 if case == SCREENING else 3):
        raise ValueError(f"Frozen chapter inventory changed: {case}")
    return {key: {"id": key, "viewImage": html.unescape(image), "title": html.unescape(title)}
            for key, image, title, _ in matched}


def make_chapter(meta, poses, parts, observation, *, required, shadow=False):
    if len(poses) != 25:
        raise ValueError("Expected 25 replay frames")
    return meta | {
        "acquisition": "runtime-slicer", "frames": len(poses), "evidenceFrame": 12, "pose": poses[12],
        "poses": poses, "stepMm": 0.0, "parts": parts, "requiredParts": required,
        "marks": [], "measurement": "", "exceptions": [], "observation": observation,
    } | ({"shadowPart": "focused-papilla"} if shadow else {})


def screening_chapters(player):
    native = frozen_chapters(player, SCREENING)
    exterior = AnteriorSurface(*mesh("torso-survey"))
    base = ["torso-survey", "posterior-wall", "pectoralis", "survey-papilla", "survey-lobes"]
    stations = []
    locator_poses = [seat(exterior, 70, z, [1, 0, 0], width=48, depth=100)
                     for z in np.linspace(310, 240, 25)]
    stations.append(make_chapter(
        native["breast-screen-map"], locator_poses, base + ["right-survey-fat", "survey-mantle"],
        "Follow the cranial-to-caudal right breast pass in the pose view. The original coverage diagram maps the bilateral band plan.",
        required=["right-survey-fat"],
    ))
    for side, bands in BANDS.items():
        for band, (z, start, stop) in enumerate(bands):
            poses = [seat(exterior, x, z, [0, 0, 1], width=48, depth=120)
                     for x in np.linspace(start, stop, 25)]
            primary = f"{side}-survey-fat"
            scope = (
                f"Follow the medial-to-lateral pass through the modeled {side} upper breast. Exact axillary-tail gland localization remains unavailable."
                if band == 0 else
                f"Follow the medial-to-lateral pass through the modeled {side} nipple region and observe the adjacent fat layer."
                if band == 1 else
                f"Follow the medial-to-lateral lower {side} breast pass toward the modeled fold. Observe the fat anterior to the visible pectoralis."
            )
            part_ids = base + [primary] + (["survey-mantle"] if side == "right" else [])
            chapter = make_chapter(native[f"breast-screen-{side}-{band}"], poses, part_ids,
                                   scope, required=[primary])
            if side == "right" and band == 1:
                chapter["exemplar"] = {
                    "sweep": "breast", "frame": 12, "referenceKind": "modeled",
                    "observation": "Locate the shallow modeled fibroglandular mantle anterior to the retromammary layer and chest wall.",
                }
            stations.append(chapter)
    return stations


def focused_chapters(player):
    native = frozen_chapters(player, LIMITED)
    torso, tf = mesh("torso-focused")
    nipple, nf = mesh("focused-papilla")
    exterior = AnteriorSurface(torso, tf)
    seating = AnteriorSurface(np.vstack([torso, nipple]), np.vstack([tf, nf + len(torso)]))
    vertices = nipple[nipple[:, 0] < 0]
    papilla = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    x, _, z = papilla
    parts = ["torso-focused", "posterior-wall", "pectoralis", "focused-lobes", "left-focused-fat", "focused-papilla"]
    adjacent = [seat(exterior, x + shift, z + 12, [0, 0, 1], width=44, depth=135)
                for shift in np.linspace(-10, 10, 25)]
    first = [seat(seating, x + shift, z + .18, [1, 0, 0], width=42, depth=76)
             for shift in np.linspace(-.55, .55, 25)]
    retry = [seat(seating, x + 3.4 + shift, z + .45, [.78, 0, .63], width=42, depth=76, angular=14)
             for shift in np.linspace(-.48, .48, 25)]
    return [
        make_chapter(native["breast-limited-adjacent"], adjacent, parts,
                     "Trace the adjacent left breast fat and visible posterior layers. The separate retroareolar attempts test the symptomatic window.",
                     required=["left-focused-fat"]),
        make_chapter(native["breast-retro-limited"], first, parts,
                     "The left papilla blocks part of the retroareolar window. Adjacent fat remains visible.",
                     required=["left-focused-fat", "focused-papilla"], shadow=True),
        make_chapter(native["breast-retro-limited-repeat"], retry, parts,
                     "The changed left retroareolar approach shifts the modeled nipple shadow. The original pain-limited exam remains incomplete.",
                     required=["left-focused-fat", "focused-papilla"], shadow=True),
    ]


def build(player, bundle, case):
    by_case = {row["id"]: row for row in json.loads((STUDY / "cases/organs/cases.json").read_bytes())}
    record = by_case[case]
    if case == SCREENING:
        chapters = screening_chapters(player)
        record["limitations"] = (
            "Fictional visit. BI-RADS 1 is the original modeled finding. The registered passes teach regional orientation and shading in the HRA model. "
            "They provide neither a complete patient screening coverage claim nor diagnostic tissue classification. "
            "The axillary-tail gland and Worked duct tracing are held."
        )
    else:
        chapters = focused_chapters(player)
        record["limitations"] = (
            "Fictional visit. The two registered papillary projections illustrate partial visibility. "
            "Gel, compression response and pain are retained as context from the original teaching visit. "
            "The obscured region has no measured lesion or assigned negative finding."
        )
    freeze = json.loads((bundle / FREEZE).read_bytes())
    record["workedSlicer"] = {
        "runtimeSource": "worked-hra-breast",
        "mediaRoot": "breast-hra/",
        "coordinates": freeze["coordinates"], "material": freeze["material"],
        "parts": [declared_part(part_id) for part_id in dict.fromkeys(
            part_id for chapter in chapters for part_id in chapter["parts"]
        )],
        "chapters": chapters,
    }
    verification = {
        "breastReference": "breastReference",
        "missingMesh": [{
            "mesh": declared_part("right-survey-fat" if case == SCREENING else "focused-papilla")["file"],
            "affected": "breast-screen-right-1" if case == SCREENING else "breast-retro-limited",
            "healthy": "breast-screen-left-1" if case == SCREENING else "breast-limited-adjacent",
        }],
    }
    receipt = STUDY / "gallery-worked/receipt.json"
    result = {
        "version": 1, "baselineManifest": BASELINE, "workedReceiptSha256": sha256(receipt.read_bytes()).hexdigest(),
        "owner": "organs", "standaloneSweep": "breast" if case == SCREENING else "breast-subareolar",
        "familyTitle": "Breast and axilla", "record": record, "approvedExceptions": {}, "media": {},
        "evidence": {"freeze": claim(bundle / FREEZE, bundle)}, "verification": verification,
    }
    if case == LIMITED:
        result["proposedExceptions"] = {
            "papillary-shadow": {
                "part": "Left papillary acoustic shadow", "category": "acoustic-phenomenon",
                "chapters": ["breast-retro-limited", "breast-retro-limited-repeat"], "evidence": "breastReference",
            },
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--case", choices=(SCREENING, LIMITED), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encoded(build(args.player, args.bundle, args.case)))


if __name__ == "__main__":
    main()
