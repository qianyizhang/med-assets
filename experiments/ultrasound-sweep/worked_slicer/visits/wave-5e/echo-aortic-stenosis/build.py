"""Replay the opt-in standalone AS authoring declaration from exact saved Worked evidence."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import math
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from worked_slicer.compact import encoded, load_visit
from worked_slicer.schema import visit_data

from assetkit.registry import AssetRegistry

HOME_DIR = Path(__file__).resolve().parent
REPO = HOME_DIR.parents[5]
CASE = "echo-aortic-stenosis"
BASE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
CASES = "experiments/ultrasound-sweep/cases/echo/cases.json"
CASES_SHA = "5338cb13ad3fc7bc425b34f313f5988753cdaaa216d35a8bebb0fef24294b3a3"
SAVED_SHA = "3b9fa0ff83cef8f71f1762fdf3a299de2c6de2f94e3af352f2363bd53bbb58ba"
PORTS = {
    kind: f"models/cardiac_echo_{kind}/asset.record.json"
    for kind in ("chambers", "valves", "chest")
}
CHEST = ("skin", "bones", "cartilage")
PARTS = (
    "lv-wall",
    "lv-lumen",
    "la-wall",
    "la-lumen",
    "rv-wall",
    "rv-lumen",
    "ra-wall",
    "ra-lumen",
    "lvot-wall",
    "lvot-lumen",
    "aorta-wall",
    "aorta-lumen",
    "rvot-wall",
    "rvot-lumen",
    "mitral-hinge",
    "mitral-sheet-a",
    "mitral-sheet-b",
    "tricuspid-hinge",
    "tricuspid-sheet-a",
    "tricuspid-sheet-b",
    "aortic-hinge",
    "aortic-cusp-a",
    "aortic-cusp-b",
    "aortic-cusp-c",
    "as-calcific-a",
    "as-calcific-b",
    "as-calcific-c",
    *CHEST,
)
MORPH = ("psax-av-section", "plax-section")
SPECTRAL = ("a5c-doppler-lvot", "a5c-doppler-aortic", "right-parasternal-doppler-aortic")
DIAMETER = "plax-diameter"
CUSP = ("aortic-cusp-a", "aortic-cusp-b", "aortic-cusp-c")
CALCIFIC = ("as-calcific-a", "as-calcific-b", "as-calcific-c")
AORTIC_SYSTEM = (
    "lvot-lumen",
    "lvot-wall",
    "aorta-lumen",
    "aorta-wall",
    "aortic-hinge",
    *CUSP,
    *CALCIFIC,
)
EXPECTED = {
    "psax-av-section": "Restricted systolic opening · three cusps and visible calcific deposit",
    "plax-section": "Restricted valve and visible calcific cusp edges",
    DIAMETER: "LVOT diameter 21.0 mm",
    "a5c-doppler-lvot": "LVOT VTI 18.8 cm",
    "a5c-doppler-aortic": "Peak −3.59 m/s",
    "right-parasternal-doppler-aortic": "Peak +4.54 m/s · mean gradient 45 mmHg · valve VTI 109.4 cm",
}
OBSERVATION = {
    "psax-av-section": (
        "Inspect the separated cusp edges and calcific return in the saved systolic short-axis cut. "
        "Compare with the mobile valve at the same phase and plane."
    ),
    "plax-section": (
        "Trace the LV outflow into the aortic root. In end systole this plane shows two calcific cusp "
        "edges. The matched ejection comparison shows reduced excursion."
    ),
    DIAMETER: "Follow the visible inner edges across the LVOT in the saved mid-systolic plane.",
    "a5c-doppler-lvot": "The finite PW gate sits proximal to the acceleration zone.",
    "a5c-doppler-aortic": "Follow the signed component of the eccentric jet in the apical beam.",
    "right-parasternal-doppler-aortic": (
        "Compare the larger toward-probe component in this distinct window. "
        "The complete settled envelope supports the gradient and valve VTI."
    ),
}


def digest(data):
    return sha256(data).hexdigest()


def read(path, expected=None):
    raw = path.read_bytes()
    if expected and digest(raw) != expected:
        raise ValueError(f"Exact input differs: {path}")
    return json.loads(raw)


def part_row(key):
    calibrated = key in CUSP
    family = (
        "chest"
        if key in CHEST
        else "valves"
        if ("hinge" in key or "sheet" in key or "cusp" in key or "calcific" in key)
        else "chambers"
    )
    owner = PORTS[family]
    record = load_recipe_asset(REPO / owner)
    revision = record["revisions"][0]
    name = f"as-{key}" if calibrated else key
    export = next(row for row in revision["exports"] if row["id"] == name)
    raw = (REPO / export["path"]).read_bytes()
    if len(raw) != export["bytes"] or digest(raw) != export["sha256"]:
        raise ValueError(f"Governed mesh mismatch: {key}")
    category = (
        None
        if family == "chest"
        else ("lumen" if key.endswith("-lumen") else "calculus" if key in CALCIFIC else "wall")
    )
    color = {
        "skin": "#b58d79",
        "bones": "#dfcfbc",
        "cartilage": "#b8b6a1",
    }.get(key, "#fff3bc" if key in CALCIFIC else "#b4776e")
    return dict(
        id=key,
        label=key.replace("-", " ").capitalize(),
        file=f"{key}.{'raw' if key in CHEST else 'mesh'}",
        ref=dict(
            asset=record["assetId"], record=owner, revision=revision["revisionId"], export=name
        ),
        sha256=export["sha256"],
        bytes=export["bytes"],
        tissue=category,
        displayOnly=key in CHEST,
        color=color,
        opacity=0.70,
    )


def claim(bundle, file):
    raw = (bundle / file).read_bytes()
    return dict(path=f"{CASE}/{file}", bundle="batch", bytes=len(raw), sha256=digest(raw))


def pose_for(plane):
    return dict(
        contact=plane["origin"],
        width=plane["right"],
        beam=plane["down"],
        fieldDepthMm=plane["depth"],
        fieldWidthMm=2 * plane["depth"] * math.tan(plane["halfAngle"]),
    )


def project(plane, world):
    step = [value - origin for value, origin in zip(world, plane["origin"], strict=True)]
    return [
        sum(x * y for x, y in zip(step, plane[axis], strict=True)) for axis in ("right", "down")
    ]


def marks(chapter, flow):
    world = flow["lvotDiameter"]["referenceTipsEchoMm"]
    local = [project(chapter["plane"], point) for point in world]
    center = [(a + b) / 2 for a, b in zip(*local, strict=True)]
    delta = [b - a for a, b in zip(*local, strict=True)]
    chord = math.hypot(*delta)
    return [
        dict(
            id="lvot-diameter",
            part="lvot-lumen",
            axis="width",
            atMm=center[1],
            scene=True,
            lineMm=dict(point=center, direction=[d / chord for d in delta]),
        )
    ]


def case_ras(point, body):
    joined = [
        body["originMm"][i] + sum(point[j] * body["axes"][j][i] for j in range(3)) for i in range(3)
    ]
    return [-joined[0], joined[2], joined[1]]


def local_chapter(frozen, flow):
    id = frozen["id"]
    echo = {key: frozen[key] for key in ("view", "mode", "signal")}
    requested = AORTIC_SYSTEM
    if id == MORPH[0]:
        requested = ("aorta-wall", "aorta-lumen", "aortic-hinge", *CUSP, "as-calcific-a")
    elif id == MORPH[1]:
        requested = ("aorta-wall", "aorta-lumen", "aortic-hinge", *CUSP[:2], *CALCIFIC[:2])
    elif id == DIAMETER:
        requested = ("lvot-lumen", "lvot-wall", "aorta-lumen", "aortic-hinge")
    if id == DIAMETER:
        echo["referenceTips"] = flow["lvotDiameter"]["referenceTipsEchoMm"]
    return dict(
        id=id,
        title=frozen["title"],
        viewImage=frozen["viewImage"],
        observation=OBSERVATION[id],
        measurement=EXPECTED[id],
        frames=frozen["frames"],
        evidenceFrame=frozen["evidenceFrame"],
        acquisition="runtime-slicer",
        pose=pose_for(frozen["plane"]),
        stepMm=0,
        echo=echo,
        parts=list(PARTS),
        requiredParts=list(requested),
        exceptions=[],
        marks=marks(frozen, flow) if id == DIAMETER else [],
    )


def accuracy(saved, geometry, flow, cage, spectral, body):
    records = {}
    for frozen in saved:
        id = frozen["id"]
        calipers: dict[str, dict[str, object]] = {}
        records[id] = dict(
            pass_=True,
            savedFrame=frozen["evidenceFrame"],
            mechanicalPhase=frozen["officialModelPhase"],
            pose=pose_for(frozen["plane"]),
            calipers=calipers,
            visibility=cage[id],
        )
        row = records[id]
        row["pass"] = row.pop("pass_")
        if id in MORPH:
            name = "PSAX AV" if id == MORPH[0] else "PLAX AV saved ES"
            row["contours"] = geometry["cuts"][name]
            row["reference"] = (
                "Governed E1 eccentric restricted surfaces and matched mobile source."
            )
            row["signedExcursions"] = geometry["apertures"]["0.2"]
            row["pass"] = all(cut["pass"] for cut in row["contours"].values()) and all(
                result["status"] == "clear" for result in cage[id]["targets"].values()
            )
        elif id == DIAMETER:
            caliper = flow["lvotDiameter"]
            endpoints_pass = max(caliper["endpointErrorsMm"]) <= 0.5
            calipers["lvot-diameter"] = {
                "pass": endpoints_pass,
                "referenceEndpointsMm": [
                    project(frozen["plane"], point) for point in caliper["referenceTipsEchoMm"]
                ],
                "referenceSceneEndpointsMm": [
                    case_ras(point, body) for point in caliper["referenceTipsEchoMm"]
                ],
                "actualEndpointsMm": [
                    project(frozen["plane"], point) for point in caliper["actualTipsEchoMm"]
                ],
                "endpointErrorsMm": caliper["endpointErrorsMm"],
                "errorsMm": caliper["endpointErrorsMm"],
                "toleranceMm": 0.5,
                "lengthMm": caliper["measuredMm"],
            }
            row["pass"] = endpoints_pass and cage[id]["visibility"]["status"] == "clear"
            row["reference"] = (
                "Measured calibrated E1 LVOT lumen against exact 21 mm reference tips."
            )
        else:
            row["reference"] = (
                "Dynamic loaded E1 finite specimen; camera is the exact frozen saved physical beam."
            )
            row["signal"] = spectral[id]
            row["pass"] = (
                spectral[id]["status"] == "measured" and cage[id]["visibility"]["status"] == "clear"
            )
    return {
        "pass": all(row["pass"] for row in records.values()),
        "limitMm": 0.5,
        "chapters": records,
    }


def impression(flow, spectral):
    lvot = spectral[SPECTRAL[0]]
    apical = spectral[SPECTRAL[1]]
    best = spectral[SPECTRAL[2]]
    if min(best["peakMps"], -apical["peakMps"]) <= 0 or best["peakMps"] <= abs(apical["peakMps"]):
        raise ValueError("The two different signed CW windows must support the best envelope")
    ratio = lvot["vtiCm"] / best["vtiCm"]
    area = math.pi * (flow["lvotDiameter"]["measuredMm"] / 20) ** 2 * ratio
    return (
        f"Severe high-gradient aortic stenosis in this modeled visit. The right parasternal window gives "
        f"{best['peakMps']:.2f} m/s and a mean gradient of {best['meanGradientMmHg']:.0f} mmHg. "
        f"LVOT VTI {lvot['vtiCm']:.1f} cm and valve VTI {best['vtiCm']:.1f} cm give a ratio of {ratio:.2f} "
        f"and an effective valve area of {area:.2f} cm²."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--visit", type=Path, default=HOME_DIR / "visit.json")
    args = parser.parse_args()
    root = REPO / ".artifacts/wave-5e-bundles"
    case = next(
        row
        for row in read(root / "baseline/saved-echo.json", SAVED_SHA)["cases"]
        if row["id"] == CASE
    )
    geometry = read(
        root / "pretrial/valves/geometry.json",
        "6a3d70911901fef9bc5834a2364eff959879bb5335a537605a160b35a64b77ad",
    )
    flow = read(
        root / "pretrial/valves/flow.json",
        "729bcdba9992287fcd2f46a3641747cd9006fe85cd3e26a9ca1173e3884e8832",
    )
    body = read(root / "pretrial/chest/windows.json")["body"]
    cage = read(args.bundle / "cage-preflight.json")
    spectral = read(args.bundle / "dynamic-signal.json")
    saved = case["acquisitions"]
    restricted = next(row for row in read(REPO / CASES, CASES_SHA) if row["id"] == CASE)
    restricted["summary"] = (
        "A registered modeled aortic stenosis visit. Inspect the restricted valve, measure the LVOT and "
        "compare the two signed Doppler envelopes from one eccentric jet."
    )
    restricted["impression"] = impression(flow, spectral)
    restricted["limitations"] = (
        "The finite jet and calcific valve are modeled. The short-axis comparison uses the governed "
        "eccentric stenosis variant. The long-axis cut displays two cusp edges. Geometric opening and "
        "Doppler effective area measure different features. The acquired comparison comes from a separate exam."
    )
    config = dict(
        mediaRoot=f"wave5e-{CASE}/",
        runtimeSource="registered-echo",
        coordinates={
            "voxelMm": 1,
            "rasMmFromVoxel": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        },
        material={"mode": "authored-background"},
        parts=[part_row(key) for key in PARTS],
        chapters=[local_chapter(item, flow) for item in saved],
        reportRequires={
            "chapters": [item["id"] for item in saved],
            "unavailable": "The registered impression needs visible valve anatomy, the measured LVOT and both settled Doppler envelopes.",
        },
    )
    restricted["workedSlicer"] = config
    copyfile(HOME_DIR / "wave5e-as-signal.js", args.bundle / "wave5e-as-signal.js")
    witness = accuracy(saved, geometry, flow, cage, spectral, body)
    if not witness["pass"]:
        raise ValueError(
            "At least one exact saved acquisition failed; preserve that chapter on ordinary playback"
        )
    (args.bundle / "accuracy.json").write_bytes(encoded(witness))
    visit = dict(
        version=2,
        owner="echo",
        familyTitle="Adult echocardiography",
        standaloneSweep="cardiac-a4c",
        baselineManifest=BASE,
        workedReceiptSha256=RECEIPT,
        record=restricted,
        approvedExceptions={},
        proposedExceptions=[
            dict(
                category="signal-measurement",
                chapters=list(SPECTRAL),
                evidence="accuracy",
                decision="Proposed for Wave 5E-3 review",
                scope="Registered modeled finite proximal PW and two complete signed CW windows through one patent eccentric jet.",
            )
        ],
        modules={
            "wave5e-as-signal.js": {
                name: value
                for name, value in claim(args.bundle, "wave5e-as-signal.js").items()
                if name in {"bytes", "sha256"}
            }
        },
        media={},
        evidence={"accuracy": claim(args.bundle, "accuracy.json")},
        verification={
            "accuracy": "accuracy",
            "missingMesh": [
                {"part": "lvot-lumen", "affected": DIAMETER, "healthy": MORPH[0]},
                {"part": "as-calcific-b", "affected": MORPH[1], "healthy": MORPH[0]},
            ],
        },
    )
    raw = encoded(visit)
    if len(raw) > 250000 or raw.count(b"\n") > 2500:
        raise ValueError("Compact visit budget exceeded")
    args.visit.write_bytes(raw)
    visit_data(load_visit(args.visit)[0], AssetRegistry.load_records(REPO, list(PORTS.values())))
    print(f"Qualified {len(saved)} exact saved AS acquisitions.")


if __name__ == "__main__":
    main()
