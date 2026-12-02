"""Prepare the two opt-in s1233 survey declarations from the sealed player and native case."""

import argparse
import html
import json
import math
import re
import runpy
from hashlib import sha256
from pathlib import Path

import numpy as np
from abdomen_tracks import read_tracks
from delivery import decode_mesh
from reference import (
    HERE,
    NATIVE_LABELS,
    REPO,
    STUDY,
    case_path,
    compute_visit,
    json_bytes,
    native_masks,
    sample,
)
from tail import render_tail

from assetkit.registry import AssetRegistry, RecordExportRef

PREFIX = "/ultrasound-player/worked/"
MANIFEST = "e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49"
MEDIA_ROOT = "abdomen-s1233/"
PILOT = STUDY / "worked_slicer/visits/thyroid-normal/visit.json"
SWEEP_SOURCES = {
    "abd-liver": ("liver", 1, "liver"),
    "liver-trans": ("liver", 8, "liver"),
    "abd-gb": ("gallbladder", 12, "gallbladder"),
    "abd-gb-short": ("gallbladder", 48, "gallbladder"),
    "gb-short-limited-visit": ("gallbladder", 48, "gallbladder"),
    "abd-pancreas": ("pancreas", 12, "pancreas"),
    "pancreatic-head": ("pancreas", 48, "pancreas"),
    "abd-spleen": ("spleen", 12, "spleen"),
    "spleen-trans": ("spleen", 48, "spleen"),
    "abd-right-kidney": ("kidney-right", 12, "kidney-right"),
    "abd-right-kidney-trans": ("kidney-right", 48, "kidney-right"),
    "right-renal-trans": ("kidney-right", 48, "kidney-right"),
    "abd-left-kidney": ("kidney-left", 12, "kidney-left"),
    "abd-left-kidney-trans": ("kidney-left", 48, "kidney-left"),
    "left-renal-trans": ("kidney-left", 48, "kidney-left"),
    "abd-vessels": ("aorta", 48, "aorta"),
    "aorta-long": ("aorta", 12, "aorta"),
    "ivc-long": ("ivc", 12, "ivc"),
}
KNOWN_HOLDS = {
    "abd-portal-doppler": "The worked illustration supplies hepatopetal direction. The exact portal exterior is governed, but the saved sample gate and the illustrated flow direction lack a common native pose and signal registration.",
    "abd-hepatic-vein-doppler": "The native CT lacks a separate hepatic-vein label. The governed alternative junction gives orientation, while the saved Doppler beam, gate and illustrated phasic signal lack shared registration.",
    "abd-cbd": "The native s1233 pin set has no independently localized extrahepatic lumen or wall endpoints for the 4 mm worked measurement.",
    "abd-left-liver": "A matched subxiphoid plane with the left portal landmark is still required.",
}
OBSERVATIONS = {
    "abd-liver": "Trace the right hepatic lobe and portal branches in the registered oblique acquisition. A full craniocaudal span is unavailable in this field.",
    "liver-trans": "Inspect the right hepatic parenchyma and portal branches in the early oblique transverse pass.",
    "abd-gb": "Trace the fundus and body into the narrowing neck. The registered label supplies the exterior and visible lumen outline. Anterior wall thickness is unavailable.",
    "abd-gb-short": "Inspect the short-axis window at the end of the native rotation and follow the visible lumen in the neighboring frames.",
    "gb-short-limited-visit": "Inspect the short-axis window at the end of the native rotation and follow the visible lumen in the neighboring frames.",
    "abd-pancreas": "Use the registered CT labels and 3D exterior for gross pancreatic orientation beside the portal and splenic venous landmark. Exact section tracing, measurements and internal anatomy remain outside this view.",
    "pancreatic-head": "Orient the head and uncinate region in the right-sided oblique acquisition. The r02 pose supports exterior orientation. Exact pancreatic section tracing and measurements remain unavailable.",
    "abd-spleen": "Find the convex diaphragmatic face, hilum and visible poles. This saved oblique long-axis view supports orientation. A full maximal span is unavailable.",
    "abd-right-kidney": "Locate the poles and hilar recess. The reference pole-to-pole chord crosses the recess. A continuous-tissue caliper is unavailable.",
    "abd-left-kidney": "Locate both poles and the medial indentation in the native long-axis acquisition. A full pole-to-pole length is unavailable at this stop.",
    "abd-vessels": "Trace the aorta beside the vena cava. Measure the segmented aortic anterior–posterior chord in the registered transverse plane.",
    "ivc-long": "Trace the cava beside the liver. Open the authored comparison to locate the hepatic venous entries. This static acquisition supports the outline and branch orientation.",
}
WITHHELD = {
    "abd-liver": "Full craniocaudal span unavailable",
    "abd-gb": "Anterior wall thickness unavailable",
    "abd-spleen": "Full maximal span unavailable",
    "abd-right-kidney": "Continuous-tissue caliper unavailable",
    "abd-left-kidney": "Full pole-to-pole length unavailable",
}

STYLE = {
    "torso": ("Skin context", "#cb9c80"), "ribs": ("Ribs", "#dacaad"),
    "liver": ("Liver", "#ad6155"), "pancreas": ("Pancreas", "#e4b381"),
    "spleen": ("Spleen", "#a46a92"), "kidney-left": ("Left kidney", "#ca9b6c"),
    "kidney-right": ("Right kidney", "#ca9b6c"), "aorta": ("Aorta", "#dc7462"),
    "ivc": ("Inferior vena cava", "#789fd5"), "portal-vein": ("Portal and splenic veins", "#799ac4"),
    "gallbladder": ("Gallbladder", "#3fbf9e"),
}
IDS = {
    "inferior_vena_cava": "ivc",
    "portal_vein_and_splenic_vein": "portal-vein",
    "kidney_left": "kidney-left",
    "kidney_right": "kidney-right",
}


def asset_claim(path, relative):
    raw = path.read_bytes()
    return {"path": relative, "sha256": sha256(raw).hexdigest(), "bytes": len(raw), "bundle": "batch"}


def digest(raw):
    return sha256(raw).hexdigest()


class SealedPlayer:
    def __init__(self, player, manifest):
        raw = manifest.read_bytes()
        if digest(raw) != MANIFEST:
            raise ValueError("The survey baseline does not match the sealed Gallery")
        self.routes = json.loads(raw)["routes"]
        self.player = player
        self.tours = {row["id"]: row for row in self.script("abdomen-tours.js")}
        self.records = {
            json.loads(path.read_bytes())["assetId"]: path.relative_to(REPO).as_posix()
            for path in (REPO / "models").glob("*/asset.record.json")
        }
        self.tracks = {row["id"]: row for row in read_tracks()}
        self.used_routes = {}
        self.registry = AssetRegistry.load_records(REPO, sorted({
            self.records[pin["asset"]]
            for tour in self.tracks.values() if tour["id"] in {row[0] for row in SWEEP_SOURCES.values()}
            for pin in tour["sceneAssets"].values()
        }))

    def read(self, path):
        raw = (self.player / path).read_bytes()
        claim = self.routes[PREFIX + path]
        identity = (digest(raw), len(raw))
        if identity != (claim["sha256"], claim["bytes"]):
            raise ValueError(f"Survey sealed route differs: {path}")
        if hasattr(self, "used_routes"):
            self.used_routes[path] = {"sha256": identity[0], "bytes": identity[1]}
        return raw

    def script(self, path):
        return json.loads(self.read(path).decode().split("=", 1)[1].strip().removesuffix(";"))

    def chapter_rows(self, visit):
        tour = self.read(f"tours/abdomen/{visit}.html").decode()
        rows = {}
        for key, image, title, observation, rest in re.findall(
            r'<section class="chapter" id="([^"]+)" hidden\s+data-view-image="([^"]+)" '
            r'data-evidence-frame="12"[^>]*>\s*<div><h2>(.*?)</h2><p>(.*?)</p></div>(.*?)</section>',
            tour, re.S,
        ):
            rows[key] = {
                "id": key, "title": html.unescape(title), "viewImage": html.unescape(image),
                "observation": html.unescape(observation), "frames": 25, "evidenceFrame": 12,
                "marks": [], "measurement": "", "exceptions": [],
            }
            if match := re.search(r'pathology/index.html\?scene=([0-9a-f]{64})', rest):
                sha = match.group(1)
                scene = json.loads(self.read(f"pathology/scenes/{sha}.json"))
                rows[key]["pathology"] = {"sceneSha256": sha, "observation": scene["observation"]}
        expected = 20 if visit == "abdomen-survey" else 16
        if len(rows) != expected:
            raise ValueError(f"Expected all {expected} original chapter IDs for {visit}, got {len(rows)}")
        return rows

    def structure(self, tour, key):
        row = self.tours[tour]
        asset_pin = self.tracks[tour]["sceneAssets"][key]
        ref = {name: asset_pin[name] for name in ("asset", "revision", "export")}
        ref["record"] = self.records[ref["asset"]]
        _, _, export = self.registry.require_record_export(RecordExportRef.model_validate(ref))
        root = row["assetRoot"].removeprefix("./")
        source = row.get("meshPaths", {}).get(key, f"{root}scenes/{key}.mesh")
        if key in row["sceneAssets"] and row["sceneAssets"][key] == asset_pin:
            claimed = self.read(source)
            if (digest(claimed), len(claimed)) != (export.sha256, export.bytes):
                raise ValueError(f"Sealed and governed export differ for {tour}/{key}")
        slot = IDS.get(key, key)
        part_id = f"{slot}-{tour}" if slot in {"torso", "ribs"} else slot
        label, color = STYLE[slot]
        look = next((item for item in row["parts"] if item["id"] == key), {})
        display_only = key in {"torso", "ribs"}
        return {
            "id": part_id, "label": label, "color": look.get("color", color), "opacity": look.get("opacity", .72),
            "displayOnly": display_only, "tissue": None if display_only else (
                "lumen" if slot in {"portal-vein", "aorta", "ivc", "gallbladder"} else "abdomen"
            ),
            "file": f"{slot}-{export.sha256[:16]}.mesh", "ref": ref, "sha256": export.sha256,
            "bytes": export.bytes,
        }

    def station(self, sweep, frame):
        tour = self.tours[sweep]
        root = tour["assetRoot"].removeprefix("./")
        poses = self.script(f"{root}sweep.js")
        depth = tour["sectorDepthMm"]
        # The same radial sector drives the archived scan and the 3D field.
        parts = [self.structure(sweep, key) for key in self.tracks[sweep]["sceneAssets"]]
        order = np.clip(np.arange(frame - 12, frame + 13), 0, len(poses) - 1).tolist()
        if frame == len(poses) - 1:
            order[13:] = order[0:12][::-1]
        frames = []
        for native_frame in sorted(set(order)):
            scan = f"{root}media/scan-{native_frame:02}.webp"
            section = f"{root}media/section-{native_frame:02}.webp"
            self.read(scan)
            self.read(section)
            frames.append({
                "source": sweep, "frame": native_frame,
                "pose": dict(poses[native_frame], fieldDepthMm=depth,
                             fieldWidthMm=2 * (depth + 38) * math.sin(math.radians(36)),
                             lensRadiusMm=38, sectorHalfAngleDeg=36),
                "scan": "../../../" + scan, "overlay": "../../../" + section,
            })
        mapped = [next(i for i, row in enumerate(frames) if row["frame"] == n) for n in order]
        return parts, {
            "acquisition": "ct-raster", "pose": frames[mapped[12]]["pose"],
            "ct": {"frames": frames, "order": mapped, "legend": tour["overlayParts"]},
            "parts": [row["id"] for row in parts],
        }


def aorta_line(mask, pose):
    lateral, depth = np.meshgrid(np.arange(-35, 35, .1), np.arange(30, 166, .1))
    section = sample(mask, pose, lateral, depth) >= .5
    best = (0, 0)
    for index, column in enumerate(section.T):
        edges = np.flatnonzero(np.diff(column, prepend=False, append=False))
        for lo, hi in edges.reshape(-1, 2):
            best = max(best, (hi - lo, index))
    if best[0] < 80:
        raise ValueError("The transverse aortic plane lacks an adequate CT chord")
    return {"id": "aorta-ap", "part": "aorta", "axis": "depth", "atMm": float(lateral[0, best[1]]),
            "label": "Segmented AP span"}


def build_visit(player, visit_id, frozen, freeze_path, bundle, candidate_dir):
    case = next(row for row in json.loads((STUDY / "cases/organs/cases.json").read_bytes()) if row["id"] == visit_id)
    pilot = json.loads(PILOT.read_bytes())
    chapters = player.chapter_rows(visit_id)
    media = {"s1233-material.raw": asset_claim(bundle / "common/s1233-material.raw", "common/s1233-material.raw")}
    native_checks, held, assembled, part_map = {}, {}, [], {}
    aorta = native_masks(frozen, {"aorta"})["aorta"]
    out = candidate_dir / visit_id
    out.mkdir(parents=True, exist_ok=True)
    limited = visit_id == "abdomen-limited-pancreas"
    shadow = (runpy.run_path(str(HERE.parent / "abdomen-limited-pancreas/reference.py")) if limited else None)
    if shadow:
        shadow_claim, *_ = shadow["build_inputs"](frozen, out)
        mask = shadow_claim["mask"]
        file = out / mask["file"]
        media[mask["file"]] = asset_claim(file, file.relative_to(bundle).as_posix())
    tail_claim = None
    for key, chapter in chapters.items():
        if key == "abd-tail":
            tail_parts = [player.structure("spleen", slot) for slot in player.tracks["spleen"]["sceneAssets"]]
            tail_parts.append(player.structure("pancreas", "pancreas"))
            for part in tail_parts:
                part_map.setdefault(part["id"], part)
            torso = next(part for part in tail_parts if part["id"] == "torso-spleen")
            ref = RecordExportRef.model_validate(torso["ref"])
            _, _, export = player.registry.require_record_export(ref)
            raw = (REPO / export.path).read_bytes()
            if digest(raw) != torso["sha256"]:
                raise ValueError("The fitted splenic-window torso bytes changed")
            palette = [
                {"id": part["id"], "label": part["label"], "color": part["color"], "opacity": .44}
                for part in tail_parts if part["id"] in {"spleen", "pancreas"}
            ]
            tail_dir = out / "tail-window"
            try:
                frames = render_tail(case_path(frozen), frozen, decode_mesh(raw, "torso"), tail_dir, palette)
            except ValueError as error:
                held[key] = {"reason": str(error), "evidence": "surveyLedger"}
                continue
            for frame in frames:
                for field in ("scan", "overlay"):
                    name = frame[field]
                    path = out / name
                    media[name] = asset_claim(path, path.relative_to(bundle).as_posix())
            proof = tail_dir / "tail-reference.json"
            tail_claim = asset_claim(proof, proof.relative_to(bundle).as_posix())
            chapter.update(
                acquisition="ct-raster", pose=frames[12]["pose"], parts=[part["id"] for part in tail_parts],
                ct={"frames": frames, "order": list(range(25)), "legend": palette},
                observation="Follow the visible pancreatic tail from the left splenic window. The native CT label supplies the scan overlay. The r02 exterior supports orientation.",
            )
            native_checks[key] = {
                "parts": ["pancreas", "spleen"],
                "orientationOnly": {"pancreas": "r02 exterior orientation only"},
            }
            assembled.append(chapter)
            continue
        if shadow and key in shadow["ATTEMPTS"]:
            parts = [player.structure("pancreas", slot) for slot in player.tracks["pancreas"]["sceneAssets"]]
            for part in parts:
                part_map.setdefault(part["id"], part)
            chapter.update(
                acquisition="runtime-slicer", pose=shadow["pin_pose"](shadow["ATTEMPTS"][key]),
                parts=[part["id"] for part in parts], stepMm=shadow["STEP_MM"], shadow=mask,
                observation=(
                    "The registered bowel gas casts a shadow over the pancreatic body and the part of the tail in frame. "
                    "The head remains visible. The full exterior in the pose is for orientation."
                ),
            )
            native_checks[key] = {"parts": ["pancreas"], "orientationOnly": {"pancreas": "Exterior orientation only"}}
            assembled.append(chapter)
            continue
        if key in KNOWN_HOLDS:
            held[key] = {"reason": KNOWN_HOLDS[key], "evidence": "surveyLedger"}
            continue
        sweep, n, target = SWEEP_SOURCES[key]
        parts, station = player.station(sweep, n)
        for part in parts:
            existing = part_map.get(part["id"])
            if existing and existing["ref"] != part["ref"]:
                part["id"] = f"{part['id']}-{sweep}"
                station["parts"] = [part["id"] if item == existing["id"] else item for item in station["parts"]]
            part_map.setdefault(part["id"], part)
        chapter.update(station)
        chapter["observation"] = OBSERVATIONS.get(key, chapter["observation"])
        chapter["measurement"] = WITHHELD.get(key, "")
        if key == "abd-vessels":
            chapter["marks"].append(aorta_line(aorta, chapter["pose"]))
            chapter["measurement"] = "Segmented AP span"
        matching = [row["id"] for row in parts if row["id"] == target or row["id"] == f"{target}-{sweep}"]
        if len(matching) != 1 or matching[0] not in NATIVE_LABELS:
            raise ValueError(f"Unresolved survey primary reference mesh: {key}/{target}")
        check = {"parts": matching}
        if target == "pancreas":
            check["orientationOnly"] = {"pancreas": "r02 exterior orientation scope"}
        elif key == "abd-right-kidney":
            check["orientationOnly"] = {"kidney-right": "Exterior orientation over the retained medial recess"}
        native_checks[key] = check
        assembled.append(chapter)
    config = {
        "coordinates": frozen["coordinateSystem"], "material": frozen["material"], "parts": list(part_map.values()),
        "chapters": assembled, "runtimeSource": "runtime-s1233", "mediaRoot": MEDIA_ROOT,
    }
    case["workedSlicer"] = config
    if limited:
        case["limitations"] = (
            "Fictional visit. The two registered pancreatic attempts project the bowel-gas shadow "
            "from the pinned s1233 CT and gut masks. The r02 surface supports 3D exterior orientation. "
            "Exact pancreatic section tracing and calipers remain outside that scope. The archived "
            "schematic plates retain the original teaching illustrations. The report withholds "
            "measurements and a negative finding for the obscured body and tail."
        )
    else:
        case["limitations"] += " The registered s1233 sections support the named acquisition and orientation tasks. The retained schematic remains the source for the original case-wide narrative."
    declaration = {
        "version": 1, "owner": "organs", "familyTitle": "Abdomen and urinary tract", "standaloneSweep": "gallbladder",
        "baselineManifest": MANIFEST, "workedReceiptSha256": pilot["workedReceiptSha256"],
        "record": case, "approvedExceptions": {}, "heldChapters": held, "media": media,
        "provenance": {"subject": "s1233", "acquisitionContract": "wave-5-primary-acquisition"},
        "verification": {
            "abdomenReference": "abdomenReference", "nativeChecks": native_checks,
            "missingMesh": [{"mesh": part_map["aorta"]["file"], "affected": "abd-vessels", "healthy": "abd-gb"}],
        },
        "evidence": {
            "freeze": asset_claim(freeze_path, "common/frozen-s1233.json"),
            **{key: pilot["evidence"][key] for key in ("browserBaseline", "controlChapters")},
        },
    }
    if tail_claim:
        declaration["evidence"]["tailReference"] = tail_claim
    witness = compute_visit(declaration, frozen, out)
    if shadow:
        witness["shadows"] = shadow["check_windows"](declaration, frozen, out)
        declaration["proposedExceptions"] = {
            "bowel-gas": {
                "part": "Registered bowel gas", "category": "acoustic-phenomenon",
                "chapters": list(shadow["ATTEMPTS"]), "evidence": "abdomenReference",
            }
        }
    for key, row in witness["chapters"].items():
        print(visit_id, key, row["pass"], {
            part: (round(result["p95Mm"], 3) if result["p95Mm"] is not None else None, result["scope"])
            for part, result in row["contours"].items()
        }, {mark: result["endpointErrorsMm"] for mark, result in row["calipers"].items()}, flush=True)
    witness_path = out / "abdomen-accuracy.json"
    witness_path.write_bytes(json_bytes(witness))
    ledger = out / "chapter-disposition.json"
    ledger.write_bytes(json_bytes({
        "supported": [chapter["id"] for chapter in assembled], "held": held,
        "scopedMeasurements": WITHHELD, "reference": "abdomen-accuracy.json",
    }))
    declaration["evidence"]["surveyLedger"] = asset_claim(ledger, ledger.relative_to(bundle).as_posix())
    declaration["evidence"]["abdomenReference"] = asset_claim(
        witness_path, witness_path.relative_to(bundle).as_posix()
    )
    for chapter in assembled:
        if chapter["marks"]:
            reading = witness["cuts"][chapter["id"]]["calipers"][chapter["marks"][0]["id"]]
            if reading["status"] != "measured":
                raise ValueError(f"No usable aortic fallback measure in {visit_id}")
            chapter["measurement"] = f"Segmented AP span {reading['lengthMm']:.1f} mm"
    (out / "visit.json").write_text(json.dumps(declaration, indent=2, ensure_ascii=False) + "\n")
    return declaration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, required=True)
    parser.add_argument("--release-manifest", type=Path, required=True)
    parser.add_argument("--batch-bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    player = SealedPlayer(args.player, args.release_manifest)
    frozen = args.batch_bundle / "common/frozen-s1233.json"
    value = json.loads(frozen.read_bytes())
    for visit in ("abdomen-survey", "abdomen-limited-pancreas"):
        build_visit(player, visit, value, frozen, args.batch_bundle, args.output)
    (args.output / "sealed-survey-inputs.json").write_bytes(json_bytes(player.used_routes))


if __name__ == "__main__":
    main()
