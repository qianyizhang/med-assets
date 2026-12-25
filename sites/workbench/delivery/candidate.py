"""Project the frozen study into the smaller learner contract before packing."""

import json
import subprocess
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys
from med_assets.contracts import validate

from ..guides.__main__ import illustrations, selected_sources
from ..regional_player import REPO, SELECTION, Player, image_type
from .packs import canonical, digest

HERE = Path(__file__).parent
PLAN = REPO / "docs/ultrasound/v1-reference-selection.json"
ISSUES = HERE.parent / "guides/known-issues.json"
LOCK = HERE / "candidate-lock.json"
PRESET_FIELDS = (
    "id",
    "regionId",
    "pose",
    "console",
    "seed",
    "windowMm",
    "patchId",
    "variantId",
    "phase",
    "displayZoomWindowMm",
    "interruptedReceiver",
)


def read(path: Path) -> dict:
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def learner_study(document: dict) -> bytes:
    presets = [{k: p[k] for k in PRESET_FIELDS if k in p} for p in document["presets"]]
    regions = []
    for region in document["regions"]:
        ids = {p["id"] for p in presets if p["regionId"] == region["id"]}
        paths = [s for s in region["sweeps"] if s["id"] in ids]
        if len(paths) != len(ids) or {s["id"] for s in paths} != ids:
            raise ValueError("Incomplete learner sweep coverage")
        # Claims in the private catalog also describe captures and review controls.
        # Pack members carry the hashes of the actual delivered bytes instead.
        regions.append(dict(region, sweeps=paths, payloads={}))
    study = dict(
        schemaVersion=2, renderer=document["renderer"], fidelity=3, presets=presets, regions=regions
    )
    validate("GuideStudy", study)
    return canonical(study)


def field_metadata(raw: bytes) -> bytes:
    field = json.loads(raw, object_pairs_hook=unique_keys)
    if "source" in field:
        del field["source"]
        return canonical(field)
    return raw


def pinned_inputs() -> dict:
    lock = read(LOCK)
    for name, path in (("selection", PLAN), ("issues", ISSUES)):
        if digest(path.read_bytes()) != lock[name]:
            raise ValueError(f"Changed candidate {name}")
    return lock


def credit(record: dict) -> dict:
    fields = {k: record[k] for k in ("credit", "license", "url", "licenseUrl")}
    if not all(v.strip() for v in fields.values()) or not all(
        fields[k].startswith("https://") for k in ("url", "licenseUrl")
    ):
        raise ValueError("Incomplete comparison credit")
    return fields


def comparisons(app: Player, data: Path, plan: dict, bindings: dict) -> dict:
    volume = app.volume
    if volume is None or plan["pins"] != SELECTION or plan["fallback"] != "anatomy":
        raise ValueError("Different teaching selection")
    sources = selected_sources(
        volume.presets.values(),
        data / "inputs/lessons/ultrasound-anatomy/protocol-views/references.json",
        SELECTION["references"],
    )
    media = data / "media"
    ai = illustrations(media, SELECTION["illustrations"])
    refs = {}
    used = set()
    for route, use in plan["stops"].items():
        view = bindings[route]
        roles = set(use) - {"preset"}
        if not roles or not roles <= {"clinical", "illustration"}:
            raise ValueError(f"Invalid comparison roles at {route}")
        row = {}
        for role in sorted(roles):
            pin = use[role]
            details = plan["credits"][pin]
            if role == "clinical":
                binding = volume.presets[view]["registration"]["reference"]
                if not isinstance(binding, dict):
                    raise ValueError(f"Missing clinical binding at {route}")
                original = sources[binding["primaryClinical"]]
                if (
                    original["tier"] != "real-open"
                    or binding["quality"] == "mismatch"
                    or original["blobSha256"] != pin
                ):
                    raise ValueError(f"Unapproved clinical comparison at {route}")
                row.update(
                    credit(original),
                    title=original["title"],
                    limits=binding["limits"],
                    changes=details["changes"],
                )
                if not details["changes"].strip():
                    raise ValueError("Missing clinical changes")
            else:
                if ai.get(view) != pin or not details["conditioning"]:
                    raise ValueError(f"Unapproved illustration at {route}")
                row["conditioning"] = [
                    dict(credit(item), changes=item["changes"]) for item in details["conditioning"]
                ]
                if not all(item["changes"].strip() for item in row["conditioning"]):
                    raise ValueError("Missing illustration source changes")
            raw = repo_file(media, pin).read_bytes()
            if digest(raw) != pin or (
                role == "illustration" and not raw.startswith(b"\x89PNG\r\n\x1a\n")
            ):
                raise ValueError(f"Changed {role} at {route}")
            name = f"media/{pin}." + image_type(raw).split("/")[1]
            app.assets[name] = raw
            row["image" if role == "clinical" else role] = "/" + name
            used.add(pin)
        refs[route] = row
    if used != set(plan["credits"]):
        raise ValueError("Comparison credits differ from selection")
    return refs


def prepare(app: Player, data: Path, lock: dict) -> None:
    assets = app.assets
    study = learner_study(json.loads(assets["api/volumetric"]))
    if digest(study) != lock["study"]:
        raise ValueError("Changed learner study")
    bindings = json.loads(subprocess.check_output(["node", str(HERE / "selection.mjs")]))
    refs = comparisons(app, data, read(PLAN), bindings)
    assets["api/references"] = canonical(refs)
    assets["api/volumetric"] = study
    session = json.loads(assets["api/session"])
    assets["api/session"] = canonical(dict(session, volumetric=digest(study)))
