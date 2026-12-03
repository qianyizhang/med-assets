"""Identify the repository inputs to the ultrasound playback seals."""

import json
import re
from hashlib import sha256
from pathlib import PurePosixPath

from med_assets.artifacts import repo_file, unique_keys

from .runtime import RUNTIME_PACKAGE, STANDALONE_FILES
from .visits import visit_inputs

STUDY = "experiments/ultrasound-sweep"


WORKED_PACKAGE = f"{STUDY}/gallery-worked"


CLOSEOUT = "records/campaigns/ultrasound-refinement/wave-5b/closeout.json"
COMBINED_DECISION = "records/campaigns/ultrasound-refinement/wave-5-closeout.json"


WAVE_5B_RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"


FREEZER_SOURCES = (
    "sites/anatomy-gallery/tools/ultrasound_worked.py",
    f"{STUDY}/worked_slicer/canonical.py",
)


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def identity(path):
    raw = path.read_bytes()
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def discovery_inputs(study):
    paths = [
        *study.glob("*-track*.json"),
        study / "pregnancy-stages.json",
        *study.glob("research/*.json"),
        study / "carotid-survey/sources.json",
    ]
    return {p.relative_to(study).as_posix(): identity(p)["sha256"] for p in sorted(paths)}


def installed_wave_5b_receipt(package):
    receipt = package / "receipt.json"
    if receipt.is_file() and identity(receipt)["sha256"] == WAVE_5B_RECEIPT:
        return read(receipt)
    return None


def wave_5b_replay_receipt(repo, package, *, required=False):
    """Validate the exact legacy receipt against the recorded source checkout."""
    historical = installed_wave_5b_receipt(package)
    if historical is None:
        if required:
            raise ValueError("Legacy replay requires the exact Wave 5B package.")
    elif worked_inputs(repo, package=package) != historical["inputs"]:
        raise ValueError("Replay the exact Wave 5B receipt from its recorded source checkout.")
    return historical


def worked_inputs(repo, *, decision=None, package=None):
    study = repo / STUDY
    runtime = repo / RUNTIME_PACKAGE
    sources = [
        repo / "src/med_assets/collection_members.py",
        repo / "src/med_assets/ultrasound/__init__.py",
        repo / "src/med_assets/ultrasound/publication.py",
        repo / "src/med_assets/ultrasound/review.py",
        repo / "src/med_assets/ultrasound/review_archives.py",
        repo / "sites/anatomy-gallery/tools/ultrasound_worked.py",
        *(
            study / name
            for name in (
                "assemble_tours.py",
                "case_library.py",
                "exam_sweep.py",
                "exam_tours.py",
                "aaa_tours.py",
                "aaa_delivery.py",
                "survey_exemplars.py",
                "pathology_companions.py",
                "asset_qualification.py",
                "thyroid_tour.py",
                "tour_timeline.py",
                "cardiac/reference/sources.json",
                "cases/acquired/references.json",
                "gallery-discovery/receipt.json",
            )
        ),
        *study.glob("cases/*/cases.json"),
        *study.glob("cases/*/consumer.json"),
        *study.glob("cases/*/playable*.js"),
        *(runtime / name for name in (*STANDALONE_FILES, "case-scene.js", "cases/cases.css")),
        *runtime.glob("composed-tour/*.*"),
        *runtime.glob("pathology/*.*"),
        *runtime.glob("tours/case-sweep.*"),
        *study.glob("tours/aaa/*.*"),
        *study.glob("cardiac/heart-*.js"),
        *study.glob("cardiac/measure/*.js"),
    ]
    if (repo / CLOSEOUT).is_file():
        slicer = study / "worked_slicer"
        sources.extend(
            (
                repo / CLOSEOUT,
                slicer / "canonical.py",
                slicer / "schema.py",
                slicer / "overlay.py",
                runtime / "worked_slicer/slicer-registered.js",
                runtime / "worked_slicer/case-sweep-slicer.js",
                runtime / "worked_slicer/case-sweep-slicer.css",
                runtime / "worked_slicer/worked-slicer-report.js",
                runtime / "mesh-slicer.js",
                runtime / "mesh-bmode.js",
            )
        )
    package = package if package is not None else repo / WORKED_PACKAGE
    installed = package / "receipt.json"
    if decision is None and installed.is_file():
        decision = read(installed).get("closeoutDecision")
    if decision is not None:
        decision_source = repo_file(repo, relative_path(decision))
        sources.append(decision_source)
        closeout = read(decision_source)
        sources.extend(repo_file(repo, relative_path(path)) for path in closeout["recipeInputs"])
        if decision == COMBINED_DECISION:
            sources.extend(
                (
                    study / "worked_slicer/reseal_hra.py",
                    study / "worked_slicer/reseal_ct.py",
                    repo / "src/assetkit/ultrasound/poses.py",
                )
            )
            sources.extend(
                visit_inputs(
                    repo,
                    closeout["compactedPredecessorVisitSha256"].keys() | closeout["visits"].keys(),
                )
            )
    if decision != COMBINED_DECISION and (repo / CLOSEOUT).is_file():
        # Historical recipes use their original checkout and source coordinates.
        sources.extend((study / "worked_slicer/visits").glob("*/visit.json"))
        sources.extend((study / "worked_slicer/visits").glob("*/acquisition.js"))
    pins = {
        p.relative_to(repo).as_posix(): identity(p)["sha256"]
        for p in sorted(set(sources))
        if p.is_file() and not p.name.startswith("verify-")
    }
    historical = installed_wave_5b_receipt(package) if decision is None else None
    if historical is not None:
        # These producer scripts describe the historical seal. Its exact receipt pins
        # their old bytes. Playback sources still have to match the current checkout.
        pins.update({path: historical["inputs"][path] for path in FREEZER_SOURCES})
    return pins


def relative_path(value):
    path = PurePosixPath(value)
    if (
        path.as_posix() != value
        or path.is_absolute()
        or ".." in path.parts
        or not re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", value)
    ):
        raise ValueError(f"Invalid worked-exam path: {value!r}")
    return value
