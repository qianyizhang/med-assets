"""Bind the 22 saved normal carotid chapters to Wave 5C-2 anatomy and Doppler poses."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from carotid_base import (
    MANIFEST,
    NORMAL_CHAPTER_IDS,
    REPO,
    SIDES,
    STUDY,
    WORKED,
    CarotidSources,
    identity,
)
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
VISIT = HERE.name
CASES = STUDY / "cases/vascular/cases.json"
PROOF = "normal-accuracy.json"
SIGNAL = "normal-signal.json"

SIGNAL_ORACLE = """
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const [ordinaryModule, maintainedModule] = process.argv.slice(1);
const {chapters} = await import(pathToFileURL(ordinaryModule));
const {duplexSample} = await import(pathToFileURL(maintainedModule));
const {ordinary, registered} = JSON.parse(readFileSync(0, 'utf8'));
const original = chapters(ordinary);
const records = Object.fromEntries(registered.map(({id, pose, doppler, wallMargin}) => {
  if (!doppler) return [id, {}];
  const legacy = original.find(row => row.id === id);
  const flowDirection = doppler.centerlineVoxel[1].map((value, i) =>
    value - doppler.centerlineVoxel[0][i]);
  const projection = -flowDirection.reduce((sum, value, i) => sum + value * pose.beam[i], 0)
    / Math.hypot(...flowDirection);
  const direction = projection > 0 ? 'toward' : 'away';
  if (doppler.colorOnly) return [id, {status: 'color', direction}];
  const acquisition = {
    flowDirection, beamDirection: pose.beam, prfHz: doppler.prfHz,
    frequencyMHz: doppler.frequencyMHz,
    gate: { radiusFraction: 0, lengthMm: doppler.lengthMm,
      lumenDiameterMm: doppler.lengthMm + 2 * wallMargin },
  };
  const result = duplexSample(doppler.station, acquisition);
  return [id, {legacy: legacy.measurement, status: result.status, direction: result.beamDirection,
    angleDeg: result.angleDeg, ...(result.measurements ?? {})}];
}));
process.stdout.write(JSON.stringify({canonicalChapters: original.map(row => row.id), records}));
"""


def legacy_signal(case, chapters, accuracy):
    ordinary = CASES.parent / "playable.js"
    maintained = STUDY / "carotid-survey/duplex.js"
    raw = subprocess.check_output(
        ["node", "--input-type=module", "-e", SIGNAL_ORACLE, str(ordinary), str(maintained)],
        input=encoded(
            {
                "ordinary": case,
                "registered": [
                    {
                        **row,
                        "wallMargin": accuracy["chapters"][row["id"]]["gate"].get(
                            "gateToWallMarginMm"
                        ),
                    }
                    for row in chapters
                ],
            }
        ),
        cwd=REPO,
    )
    signal = json.loads(raw)
    if signal["canonicalChapters"] != [row["id"] for row in chapters]:
        raise ValueError("Chapter order or identity differs from the canonical worked case.")
    active = {row["id"]: row for row in chapters if "doppler" in row}
    rows = {key: signal["records"][key] for key in active}
    for key, row in rows.items():
        if "legacy" not in row:
            if row["status"] != "color":
                raise ValueError(f"Expected only color for {key}")
            continue
        authored = accuracy["chapters"][key]["legacyPSVEDVAngle"]
        if row["status"] != "measured" or not np.allclose(
            [row["psvCmS"], row["edvCmS"]], authored[:2], rtol=0, atol=1e-8
        ):
            raise ValueError(
                f"Registered modeled velocity differs from saved normal anchors for {key}"
            )
        row["deltaAngleDeg"] = round(row["angleDeg"] - authored[2], 9)
        row["velocityDeltaCmS"] = [
            round(row[k] - expected, 9)
            for k, expected in zip(("psvCmS", "edvCmS"), authored[:2], strict=True)
        ]
    report = {}
    for side in SIDES:
        cca = f"{side}-distal-cca"
        candidates = [f"{side}-{key}-ica" for key in ("proximal", "distal")]
        ica = max(candidates, key=lambda key: rows[key]["psvCmS"])
        report[side] = {
            "ratio": rows[ica]["psvCmS"] / rows[cca]["psvCmS"],
            "ica": ica,
            "cca": cca,
            "qualifiedCandidates": candidates,
        }
    return {
        "pass": True,
        "samples": rows,
        "ratio": report,
        "ordinaryModelSha256": identity(ordinary.read_bytes()),
        "ordinaryVelocitiesSha256": identity((CASES.parent / "playable-model.js").read_bytes()),
        "duplexModelSha256": identity(maintained.read_bytes()),
    }


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    sources = CarotidSources()
    chapters, stations = [], {}
    for key in NORMAL_CHAPTER_IDS:
        chapter, station = sources.normal_chapter(key)
        chapters.append(chapter)
        stations[key] = station
    (case,) = (row for row in json.loads(CASES.read_bytes()) if row["id"] == VISIT)
    accuracy = sources.verify(chapters, stations, output)
    (output / PROOF).write_bytes(encoded(accuracy))
    if not accuracy["pass"]:
        raise ValueError("A normal carotid saved reference cut or gate did not verify.")
    signal = legacy_signal(case, chapters, accuracy)
    (output / SIGNAL).write_bytes(encoded(signal))

    for row in chapters:
        sample = signal["samples"].get(row["id"])
        if sample is None:
            continue
        direction = sample["direction"]
        if sample["status"] == "color":
            row["measurement"] = f"Modeled color · {direction} probe"
        else:
            row["measurement"] = (
                f"Modeled PW · {direction} probe · {sample['angleDeg']:.0f}° · "
                f"PSV {sample['psvCmS']:.0f} / EDV {sample['edvCmS']:.0f} cm/s"
            )
    case["limitations"] = (
        "Registered Z-Anatomy surfaces supply the modeled cervical windows. The original plates show "
        "the schematic exam. Color, spectra and pulsatility are authored teaching signals. The windows "
        "stop at the accessible cervical segments."
    )
    case["impression"] = (
        "No plaque or Doppler evidence of ICA stenosis on either side. "
        "Both vertebral arteries show antegrade flow."
    )
    case["workedSlicer"] = {
        "coordinates": {"voxelMm": 1, "rasMmFromVoxel": np.eye(4).astype(int).tolist()},
        "runtimeSource": "z-anatomy-duplex",
        "mediaRoot": "wave5c-carotid-normal/",
        "material": {"mode": "authored-background"},
        "parts": sources.parts_for(chapters),
        "chapters": chapters,
    }
    proposed = [
        {
            "category": category,
            "chapters": [row["id"] for row in chapters if "doppler" in row],
            "decision": "proposed",
            "evidence": "normalSignal",
            "scope": scope,
        }
        for category, scope in (
            (
                "signal-measurement",
                "Authored directional in-lumen color; centered PW at 12 qualified saved atlas stations.",
            ),
            (
                "procedural-motion",
                "Authored arterial flow phase and pulsatility in these saved color and PW chapters.",
            ),
        )
    ]
    declaration = {
        "version": 2,
        "owner": "vascular",
        "familyTitle": "Bilateral carotid duplex",
        "standaloneSweep": "carotid-right",
        "baselineManifest": MANIFEST,
        "workedReceiptSha256": WORKED,
        "record": case,
        "approvedExceptions": {},
        "proposedExceptions": proposed,
        "heldChapters": {},
        "media": {},
        "evidence": {
            key: {"path": f"{VISIT}/{file}", **identity((output / file).read_bytes())}
            for key, file in (("normalAccuracy", PROOF), ("normalSignal", SIGNAL))
        },
        "verification": {
            "accuracy": "normalAccuracy",
            "missingMesh": [
                {"affected": "right-distal-cca", "healthy": "left-distal-cca", "part": "right-cca"},
                {
                    "affected": "left-proximal-ica",
                    "healthy": "right-proximal-ica",
                    "part": "left-ica",
                },
                {
                    "affected": "left-bifurcation-gray",
                    "healthy": "right-bifurcation-gray",
                    "part": "left-eca",
                },
                {
                    "affected": "right-vertebral",
                    "healthy": "left-vertebral",
                    "part": "right-vertebral",
                },
            ],
        },
    }
    (output / "visit.json").write_bytes(encoded(declaration))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
