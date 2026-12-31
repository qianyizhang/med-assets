"""Local report only. Compare declared teaching targets with the selected regional study."""

import argparse
import base64
import hashlib
import io
import json
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from assetkit.anatomy import Part
from assetkit.occupancy import Grid, Occupancy
from assetkit.solids import Solid, measure
from med_assets.artifacts import unique_keys
from med_assets.ultrasound.validation import Cut, Task, validate
from med_assets.ultrasound.validation.regression import Frame, compare_sweeps
from med_assets.ultrasound.validation.triage import assembly_reviews, route
from med_assets.ultrasound.validation.triage import settings as triage_settings
from sites.workbench.regional_player import REPO, selected_study

from .bake_regional_volumes import unpack
from .guide_screen_tasks import CHAMBERS, OTHER_TASKS
from .occupancy_fields import decode_detail, materials, registered_labels
from .raster import Raster

# Diagnostic hypotheses for the named retests. No findings are inferred from issue numbers.
# Only complete-outline tasks require every sampled point of the named section in the crop.
TASKS = {
    "pregnancy-first-normal--nt": Task(("nt-fluid", "posterior-skin", "amnion-window")),
    "pregnancy-first-abnormal--nt": Task(
        ("nuchal-fluid", "posterior-skin", "amnion"), groups=(("nuchal-fluid", 1),)
    ),
    "pregnancy-first-normal--first-spine": Task(("spinal-echoes",)),
    "pregnancy-first-normal--limb-0": Task(
        ("right-arm",),
        (
            ("right-arm", "umbilical-cord", "separate"),
            ("umbilical-cord", "fetus", "single-join"),
            ("umbilical-cord", "placenta", "intersect"),
        ),
        (("right-arm", "umbilical-cord"),),
        groups=(("right-arm", 1),),
    ),
    "pregnancy-mid-normal--posterior-fossa": Task(
        ("bio-cerebellum", "bio-cisterna-magna", "bio-calvarium"),
        outlines=("bio-calvarium", "bio-cerebellum"),
    ),
    "pregnancy-mid-normal--upper-lip": Task(
        ("bio-upper-lip", "bio-nares"),
        context=("bio-nares",),
        outlines=("bio-upper-lip",),
        groups=(("bio-upper-lip", 1),),
    ),
    "pregnancy-mid-normal--profile": Task(
        ("bio-nasal-bone", "bio-upper-lip", "forehead", "chin"),
        outlines=("bio-upper-lip", "bio-nasal-bone"),
    ),
    "pregnancy-mid-abnormal--omphalocele-sagittal": Task(
        ("wall-membrane", "wall-altered-cord", "wall-sac-fluid"),
        (("wall-altered-cord", "wall-membrane", "intersect"),),
        groups=(("wall-membrane", 1),),
    ),
    "pregnancy-mid-normal--axial-spine": Task(
        ("spinal-centers", "ossified-centers"),
        groups=(("ossified-centers", 3),),
        detail=("ossified-centers",),
    ),
    "pregnancy-mid-normal--limb-0": Task(
        ("bio-right-forearm",), groups=(("bio-right-forearm", 2),)
    ),
    "pregnancy-mid-normal--right-hand": Task(("bio-right-hand",)),
    "abdomen-survey--abd-tail": Task(
        ("pancreas", "spleen"), context=("spleen",), rivals=(("pancreas", "spleen"),)
    ),
    "abdomen-renal-obstruction--renal-right-hydro": Task(
        ("right-collecting",), groups=(("right-collecting", 1),)
    ),
    "aaa-negative--right-iliac-short": Task(("iliac-right",)),
    "aaa-positive--right-iliac-long": Task(("iliac-right",), groups=(("iliac-right", 1),)),
    "echo-normal--rv-inflow-section": Task(
        ("tricuspid-sheet-a", "tricuspid-sheet-b", "ra-lumen", "rv-lumen"),
        alternatives=("tricuspid-sheet-a", "tricuspid-sheet-b"),
        rivals=tuple((a, b) for a in CHAMBERS[:2] for b in CHAMBERS if b != a),
    ),
    "carotid-normal--right-bifurcation-gray": Task(
        ("right-cca", "right-ica", "right-eca"),
        tuple((a, "right-jugular", "separate") for a in ("right-ica", "right-eca", "right-cca")),
        (
            ("right-ica", "right-eca"),
            ("right-ica", "right-jugular"),
            ("right-eca", "right-jugular"),
        ),
    ),
    "thyroid-normal--thyroid-node": Task(
        ("right-cortex", "right-fatty-hilum", "carotid-right"),
        rivals=(("right-cortex", "internal-jugular-right"), ("right-cortex", "carotid-right")),
    ),
}


ALL_TASKS = {**TASKS, **OTHER_TASKS}


def get(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def planes(study, region, state, preset, sweep, positions):
    request = dict(
        skins=[
            base64.b64encode(study.read(path)).decode()
            for path in state.get("skinMeshes", region["skinMeshes"])
        ],
        fine=region.get("fine", False),
        preset=preset,
        sweep=sweep,
        positions=positions,
    )
    data = io.BytesIO(
        subprocess.run(
            ["node", str(Path(__file__).with_name("validation-plane.mjs"))],
            input=json.dumps(request).encode(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
    )
    for index in positions:
        info = json.loads(data.readline())
        if info["index"] != index:
            raise ValueError("Mismatched station")
        ny, nx = info["ny"], info["nx"]
        yield info, np.frombuffer(data.read(ny * nx * 20), "<f4").reshape(ny, nx, 5)
    if data.read():
        raise ValueError("Unexpected extra stations")


def sample(points, origin, spacing, volume):
    indices = np.floor((points - origin) / spacing + 0.5).astype(int)
    valid = np.all((indices >= 0) & (indices < volume.shape[::-1]), axis=-1)
    result = np.zeros(valid.shape, volume.dtype)
    result[valid] = volume[tuple(indices[valid].T[::-1])]
    return result


def section(grid, info, data, parts, labels, detail, nipple=False):
    valid = np.isfinite(data[..., 4])
    xyz = np.where(valid[..., None], data[..., :3], 0.0)
    tissue = sample(xyz, grid.origin, grid.spacing, labels)
    # Native-center proxy for an air interruption. Exempt the shader's subvoxel skin band.
    air = valid & (tissue == 0) & (data[..., 4] >= 0.8 * np.linalg.norm(grid.spacing))
    masks = {
        k: valid & sample(xyz, grid.point(p.support.start), grid.spacing, p.support.mask)
        for k, p in parts.items()
    }
    if nipple:
        masks["nipple"] = valid & (tissue == 4)
    if detail is not None:
        meta, values, code = detail
        local = (xyz - meta["center"]) @ np.array(meta["axes"]).T
        masks["ossified-centers"] = valid & (
            sample(local, meta["origin"], meta["spacing"], values) == code
        )
    return Cut(info["index"] + 1, masks, data[..., 3] == 1, air, info["supported"], info["cols"])


def inspect(study, preset, task, raster, control=None):
    region = study.regions[preset["regionId"]]
    grid = Grid(
        region["id"], tuple(region["dims"]), tuple(region["spacing"]), tuple(region["origin"])
    )
    state = (
        next(v for v in region["variants"] if v["id"] == preset["variantId"])
        if "variantId" in preset
        else region
    )
    patch = preset.get("patchId")
    labels, _ = materials(study, grid, region, state, patch, None)
    parts = {}
    solids = {}
    pins = {}
    errors = {}
    for mesh in state["displayMeshes"]:
        role = mesh["role"]
        if role not in task.names or mesh.get("patchId") not in (None, patch):
            continue
        if role in parts:
            raise ValueError(f"Duplicate part {role}")
        raw = study.read(mesh["path"])
        pins[role] = hashlib.sha256(raw).hexdigest()
        v, f = unpack(raw, role)
        try:
            solid = Solid.from_mesh(grid.frame, v, f)
        except ValueError as exc:
            errors[role] = str(exc)
            continue
        solids[role] = solid
        mask = raster.mask(v, f, np.array(grid.origin), np.array(grid.spacing), grid.dims)
        parts[role] = Part(Occupancy.from_mask(grid, role, mask), len(measure(solid.body).pieces))
    nipple = "nipple" in task.detail
    if nipple:
        meta, _ = registered_labels(study, state["volumeStem"])
        if not any(t["id"] == 4 and t["name"] == "Nipple" for t in meta["tissues"]):
            raise ValueError("Unverified nipple material")
    detail = None
    if "ossified-centers" in task.targets:
        for d in state.get("details", []):
            for t in d["tissues"]:
                if t["name"] == "Ossified vertebral centers":
                    detail = d, decode_detail(d, study.read(d["path"])), t["id"]
    sweep = next(s for s in region["sweeps"] if s["id"] == preset["id"])
    saved = sweep["target"]
    positions = list(range(max(0, saved - 1), min(len(sweep["steps"]), saved + 2)))
    cuts = []
    windows = []
    for info, data in planes(study, region, state, preset, sweep, positions):
        cuts.append(section(grid, info, data, parts, labels, detail, nipple))
        windows.append(info["window"])
    pair_pins = {}
    for a, b, relation in task.rules:
        if a in solids and b in solids:
            pair_pins[f"{a} {relation} {b}"] = [pins[a], pins[b]]
            volume = measure(solids[a].intersection(solids[b])).mm3
            parts[a] = replace(
                parts[a], intersections_mm3={**parts[a].intersections_mm3, b: round(volume, 6)}
            )
    findings = validate(task, parts, cuts)
    comparison = {}
    if control:
        # Re-seat the recorded alternate using the same runtime, with no treatment fields.
        pose = {k: v for k, v in control["pose"].items() if k != "seatingMm"}
        step = {**pose, "windowMm": control["windowMm"]}
        alternate = {**preset, "displayZoomWindowMm": control["windowMm"]}
        info, data = next(planes(study, region, state, alternate, {**sweep, "steps": [step]}, [0]))
        cut = section(grid, info, data, parts, labels, detail, nipple)
        comparison["alternateWindow"] = info["window"]
        comparison["alternate"] = route(task, validate(task, parts, [cut]))[1]
    return dict(
        saved=saved + 1,
        windows=windows,
        errors=errors,
        controls=comparison,
        region=region["id"],
        variant=preset.get("variantId"),
        patch=patch,
        pairPins=pair_pins,
        task=asdict(task),
        findings=route(task, findings),
    )


def replay(study, campaign):
    """Read the frozen v1.1 experiment's independent scan/map captures, without mounting fields."""
    receipt = hashlib.sha256()

    def read(relative):
        raw = (campaign / relative).read_bytes()
        receipt.update(relative.encode() + b"\0" + hashlib.sha256(raw).digest())
        return json.loads(raw, object_pairs_hook=unique_keys)

    capture = read("controls/capture.json")
    ids = [s["id"] for s in capture["stops"]]
    if capture["study"] != study.digest or ids != list(TASKS):
        raise ValueError("Campaign study or target order changed")
    captures = {}
    for job in read("plan/challenge.json"):
        label = job["label"]
        group, kind, index = label.split("-", 1)[0], label[4:-3], label[-2:]
        if (
            not index.isdecimal()
            or not label.startswith(f"g{job['i']:02}-")
            or label != f"{group}-{kind}-{index}"
        ):
            raise ValueError("Malformed challenge job")
        if (
            job["fields"] != ([] if kind in ("control", "return") else [kind])
            or not kind.replace("-", "").isalnum()
        ):
            raise ValueError("Wrong challenge fields")
        raw = read(f"tests/challenge/{label}.json")
        bucket = captures.setdefault(group, {}).setdefault(kind, {})
        key = job["id"]
        if raw["id"] != key or key in bucket or key not in study.presets:
            raise ValueError("Unexpected or repeated challenge preset")
        bucket[key] = [Frame(**row) for row in raw["rows"]]
    trials = {}
    for group, sets in captures.items():
        if not 1 <= int(group[1:]) <= len(ids):
            raise ValueError("Unknown challenge group")
        origin = study.presets[ids[int(group[1:]) - 1]]
        lengths = {s["id"]: len(s["steps"]) for s in study.regions[origin["regionId"]]["sweeps"]}
        scope = {
            k: lengths[k]
            for k, p in study.presets.items()
            if p["regionId"] == origin["regionId"] and p.get("variantId") == origin.get("variantId")
        }
        for field, trial in sets.items():
            if field in ("control", "return"):
                continue
            if not 1 <= int(field[1:3]) <= len(ids):
                raise ValueError("Unknown challenge target")
            target = ids[int(field[1:3]) - 1]
            if not field.startswith("v") or field in trials or target not in scope:
                raise ValueError("Trial target outside shared volume")
            rows = compare_sweeps(
                scope, sets.get("control", {}), trial, sets.get("return", {}), targets={target}
            )
            trials[field] = dict(target=target, findings=[asdict(x) for x in rows])
    if set(trials) != {
        "v01-fine",
        "v02-fine",
        "v03-fine",
        "v06-fine",
        "v08-fine",
        "v10-fine",
        "v10-fine-material",
        "v11-fine",
    }:
        raise ValueError("Incomplete or unexpected v1.1 challenge inventory")
    controls = {}
    for num in (5, 7, 9, 12, 15):
        key = ids[num - 1]
        comparison = read(
            "tests/baseline/09.json" if num == 9 else f"tests/validation/{num:02}-test.json"
        )
        if comparison["id"] != key:
            raise ValueError("Mismatched control")
        settings = comparison["rows"][21 if num == 9 else 2]["settings"]
        controls[key] = dict(pose=settings["pose"], windowMm=settings["windowMm"])
    complete = all(x["status"] != "unverified" for v in trials.values() for x in v["findings"])
    return dict(inputs=receipt.hexdigest(), complete=complete, trials=trials), controls


def historical_retests(issues, retired):
    """Keep the original screen comparable as the live issue register shrinks."""
    if issues.keys() & retired.keys() or retired.keys() != TASKS.keys() - issues.keys():
        raise ValueError("Reconcile the historical task set against the selected issues")
    if not all(isinstance(text, str) and text.strip() for text in retired.values()):
        raise ValueError("Missing retired retest")
    return {**retired, **{key: issue["retest"] for key, issue in issues.items()}}


def run(root: Path, campaign: Path | None, presets: list[str] | None):
    study = selected_study(root)
    issues = get(REPO / "sites/workbench/guides/known-issues.json")
    retired = get(REPO / "records/campaigns/ultrasound-guides-v1.0.1-retests.json")
    retests = historical_retests(issues, retired)
    if TASKS.keys() & OTHER_TASKS.keys() or ALL_TASKS.keys() != study.presets.keys():
        raise ValueError("Reconcile screen definitions with selected study")
    regression, controls = replay(study, campaign) if campaign else (None, {})
    raster = Raster()
    cases = {}
    for key in presets or TASKS:
        result = inspect(study, study.presets[key], ALL_TASKS[key], raster, controls.get(key))
        cases[key] = result

    def alerts(field):
        return {
            key: sorted(
                {
                    f["check"]
                    for group in case["findings"].values()
                    for f in group
                    if f[field] == "flag"
                }
            )
            for key, case in cases.items()
        }

    raw = alerts("status")
    flagged = alerts("review")
    assemblies = assembly_reviews(cases)
    return dict(
        reportOnly=True,
        thresholds=triage_settings(),
        rawFlagged=raw,
        flagged=flagged,
        assemblyReviews=assemblies,
        coverage=dict(
            presets=len(cases),
            rawFlags=sum(bool(x) for x in raw.values()),
            presetReviews=sum(bool(x) for x in flagged.values()),
            assemblies=len(assemblies),
        ),
        limits=[
            "One saved position per preset and its available neighbors. Repeated guide stops may differ.",
            "Named native masks and central samples only. A flag may be unrelated to the retest.",
            "Air path proxy excludes attenuation and lateral energy. No grayscale or teaching verdict.",
            "Independent review required even when every measurement is clear.",
        ],
        study=study.digest,
        renderer=study.manifest["renderer"],
        issues=len(issues),
        cases={
            key: dict(retest=retests.get(key), issueOpen=key in issues, **case)
            for key, case in cases.items()
        },
        unexamined=sorted(study.presets.keys() - cases.keys()),
        regression=regression,
        regressionStatus="archived captures"
        if regression and regression["complete"]
        else "unverified",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument(
        "--campaign", type=Path, help="Private v1.1 captures for comparison and rollback"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Screen all registered presets")
    group.add_argument("--preset", action="append", choices=ALL_TASKS)
    args = parser.parse_args()
    print(
        json.dumps(
            run(args.study, args.campaign, list(ALL_TASKS) if args.all else args.preset),
            allow_nan=False,
            indent=2,
        )
    )
