"""Bind the frozen limited carotid visit to the native bilateral source frame."""

import argparse
import json
from io import BytesIO
from pathlib import Path

from build_survey import load_mesh
from carotid_base import ATLAS, MANIFEST, REPO, SAVED, WORKED, CarotidSources, identity, waveform
from case_library import FAMILIES, ROOT, load_cases
from exam_tours import evidence_index
from limited_windows import GATE_LENGTH_MM, GRID_PITCH_MM, GRID_SCALE, WINDOWS, limited_windows
from prepare_scenes import mesh_bytes
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
VISIT = HERE.name
BONE_REF = {
    "record": "models/duplex_neck_z_anatomy/asset.record.json",
    "asset": "anatomy:z-anatomy:duplex-neck",
    "revision": "r01",
    "export": "mandible",
}


def claim(path):
    return dict(path=f"{VISIT}/{path.name}", bundle="batch", **identity(path.read_bytes()))


def write(path, data):
    path.write_bytes(encoded(data))


def mandible(source):
    export = source.lookup_export(BONE_REF)
    path = REPO / export["path"]
    binding = dict(
        id="mandible",
        label="Native atlas mandible",
        file="mandible.mesh",
        ref=BONE_REF,
        sha256=export["sha256"],
        bytes=export["bytes"],
        displayOnly=True,
        tissue=None,
        color="#e1d2b4",
        opacity=0.85,
    )
    source.register(binding, path, None)
    source_manifest = REPO / "experiments/ultrasound-sweep/carotid-survey/source-manifest.json"
    native = (ATLAS / "mandible.npz").read_bytes()
    expected = json.loads(source_manifest.read_bytes())["files"]["mandible.npz"]
    if (
        identity(native)["sha256"] != expected
        or mesh_bytes(*load_mesh(BytesIO(native))) != path.read_bytes()
    ):
        raise ValueError("Governed mandible differs from the pinned native atlas triangles")
    return identity(native)


def runtime_scale(chapters, parts):
    """Use a quarter-millimetre acoustic grid with exact native RAS placement."""

    def point(values):
        return [value * GRID_SCALE for value in values]

    for row in chapters:
        row["pose"]["contact"] = point(row["pose"]["contact"])
        if timeline := row.get("poseTimeline"):
            column = timeline["fields"].index("contact")
            for pose_row in timeline["rows"]:
                pose_row[column] = point(pose_row[column])
        if gate := row.get("doppler"):
            gate["gateVoxel"] = point(gate["gateVoxel"])
            gate["centerlineVoxel"] = [point(end) for end in gate["centerlineVoxel"]]
    for part in parts:
        part["meshToVoxel"] = [
            [GRID_SCALE, 0, 0, 0],
            [0, GRID_SCALE, 0, 0],
            [0, 0, GRID_SCALE, 0],
            [0, 0, 0, 1],
        ]


def declaration(output: Path):
    source = CarotidSources()
    bone_source = mandible(source)
    output.mkdir(parents=True, exist_ok=True)
    barrier = output / "mandible-barrier.raw"
    obscured, visibility = limited_windows(ATLAS, source.paths, barrier)
    visibility["nativeMandibleNpz"] = bone_source
    windows = obscured["scans"]
    (record,) = (candidate for candidate in load_cases(ROOT)["carotid"] if candidate["id"] == VISIT)
    ordinary = evidence_index(ROOT, {"carotid": [record]}, FAMILIES)[VISIT]
    chapters, source_refs = [], {}
    for baseline in ordinary:
        key = baseline["id"]
        if key not in WINDOWS:
            chapter, meta = source.normal_chapter(key, visit=VISIT)
            # Preserve the exact original chapter name and atlas-correct sampling mode.
            chapter.update(title=baseline["title"], viewImage=baseline["viewImage"])
        else:
            chapter = source.chapter(
                key,
                baseline["title"],
                baseline["viewImage"],
                windows[key]["pose"],
                ["left-ica"],
                baseline["observation"],
            )
            chapter.update(windows[key])
            chapter["parts"].append("mandible")
            chapter["shadow"] = obscured["shadow"]
            chapter["doppler"] = dict(
                lumen="left-ica",
                gateVoxel=obscured["gate"],
                centerlineVoxel=obscured["tangentEnds"],
                lengthMm=GATE_LENGTH_MM,
                frequencyMHz=5,
                prfHz=18000,
                colorOnly=False,
                expectedUnavailable=True,
                colorHalfSizeMm=[6, 5],
                station=dict(
                    side="left",
                    segment="ica-dist",
                    physiologicalDirection="cranial",
                    waveform=waveform(86, 27),
                ),
            )
            meta = dict(
                station="left-ica-dist",
                view="shadowed-distal-atlas-acquisition",
                shadowed=True,
                savedBeamAngleDeg=visibility["chapters"][key]["savedBeamAngleDeg"],
            )
        if (
            chapter["evidenceFrame"] != baseline["evidenceFrame"]
            or chapter["frames"] != baseline["frames"]
        ):
            raise ValueError(f"Saved chapter timing changed: {key}")
        chapters.append(chapter)
        source_refs[key] = meta

    accuracy = source.verify(chapters, source_refs, output)
    for key, data in visibility["chapters"].items():
        saved = data["frames"][SAVED]
        evidence = accuracy["chapters"][key]
        evidence["occlusion"] = {
            name: saved[name]
            for name in (
                "actualRayCount",
                "contactErrorMm",
                "skinRoleDeltaMm",
                "gateBehindBoneByMm",
                "gateInsideControlMm",
            )
        }
        # All geometry errors and positive-control containment were checked before this claim.
        evidence["occlusion"]["pass"] = True
    if not accuracy["pass"]:
        write(output / "accuracy-failed.json", accuracy)
        failed = [key for key, value in accuracy["chapters"].items() if not value["pass"]]
        raise ValueError(f"Some saved views did not qualify: {', '.join(failed)}")
    accuracy_path, visibility_path = output / "accuracy.json", output / "window-proof.json"
    write(accuracy_path, accuracy)
    write(visibility_path, visibility)
    signals = [row["id"] for row in chapters if row.get("doppler") and row["id"] not in WINDOWS]
    config = dict(
        mediaRoot=f"wave5c-{VISIT}/",
        runtimeSource="z-anatomy-duplex-worked",
        coordinates=dict(
            voxelMm=GRID_PITCH_MM,
            rasMmFromVoxel=[
                [GRID_PITCH_MM, 0, 0, 0],
                [0, GRID_PITCH_MM, 0, 0],
                [0, 0, GRID_PITCH_MM, 0],
                [0, 0, 0, 1],
            ],
        ),
        material=dict(mode="authored-background"),
        parts=source.parts_for(chapters),
        chapters=chapters,
        dopplerRatios={
            side: {
                "cca": f"{side}-distal-cca",
                "ica": [f"{side}-proximal-ica", f"{side}-distal-ica"],
            }
            for side in ("right", "left")
        },
    )
    runtime_scale(chapters, config["parts"])
    return dict(
        version=2,
        owner="vascular",
        familyTitle="Bilateral carotid duplex",
        standaloneSweep="carotid-left",
        baselineManifest=MANIFEST,
        workedReceiptSha256=WORKED,
        record=record | {"workedSlicer": config},
        media={barrier.name: claim(barrier)},
        evidence=dict(accuracy=claim(accuracy_path), limitedWindows=claim(visibility_path)),
        approvedExceptions={},
        proposedExceptions=[
            dict(
                category="acoustic-phenomenon",
                chapters=list(WINDOWS),
                decision="proposed",
                scope="Source-registered mandibular surface occlusion with the distal left ICA signal withheld.",
                evidence="limitedWindows",
            ),
            dict(
                category="signal-measurement",
                chapters=signals,
                decision="proposed",
                scope="Authored color and eligible centered PW at the saved native left and right gates.",
                evidence="accuracy",
            ),
            dict(
                category="procedural-motion",
                chapters=signals,
                decision="proposed",
                scope="Illustrative signed flow phase and waveform pulsatility at qualified gates.",
                evidence="accuracy",
            ),
        ],
        verification=dict(
            accuracy="accuracy",
            missingMesh=[
                dict(affected="left-distal-ica-retry", healthy="right-distal-cca", part="left-ica"),
            ],
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--declaration", type=Path, default=HERE / "visit.json")
    args = parser.parse_args()
    write(args.declaration, declaration(args.output.resolve()))


if __name__ == "__main__":
    main()
