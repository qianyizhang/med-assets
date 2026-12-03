"""Reproduce the RGC-007 Worked package from its exact predecessor Gallery release."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from assetkit.registry import AssetRegistry
from assetkit.ultrasound.compact import load_visit
from assetkit.ultrasound.receipts import read
from assetkit.ultrasound.schema import visit_data
from med_assets.artifacts import repo_file
from med_assets.ultrasound import load_catalog
from ultrasound_discovery import prepare_discovery
from ultrasound_worked import freeze_playback, standalone_files

from .portable import materialize_player

BASELINE = "7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09"
VISITS = ("breast-axillary-node", "breast-limited", "breast-retroareolar-cyst", "breast-supplemental-screening")


def migrate_visit(repo, player, registry, visit):
    declaration, _ = load_visit(repo / f"lessons/ultrasound-anatomy/visits/{visit}/visit.json")
    record, paths = visit_data(declaration, registry)
    parts = {part["id"]: part for part in record["workedSlicer"]["parts"]}
    page = player / f"tours/breast/{visit}-sweep.html"
    content = page.read_text()
    start = '<script id="record" type="application/json">'
    if content.count(start) != 1:
        raise ValueError(f"Expected one embedded record for {visit}")
    prefix, body = content.split(start)
    embedded, suffix = body.split("</script>", 1)
    issued = json.loads(embedded)
    if issued["id"] != visit:
        raise ValueError(f"Wrong embedded visit in {page}")
    config = issued["workedSlicer"]
    torso, = (part for part in config["parts"] if part["ref"]["export"] == "torso")
    new = parts[torso["id"]]
    media = player / "cases/organs" / config["mediaRoot"]
    old_file = repo_file(media, torso["file"], exists=False)
    # Two visits may share the same old and new files.
    old_file.unlink(missing_ok=True)
    torso.update({key: new[key] for key in ("ref", "bytes", "sha256", "file")})
    if "pose" in new:
        torso["pose"] = new["pose"]
    shutil.copyfile(paths[new["id"]], repo_file(media, new["file"], exists=False))
    record_json = json.dumps(issued, ensure_ascii=False).replace("<", r"\u003c")
    page.write_text(prefix + start + record_json + "</script>" + suffix)


def reseal(repo, baseline_release, output):
    package = repo / "experiments/ultrasound-sweep/gallery-worked"
    receipt = read(package / "receipt.json")
    catalog = load_catalog(package, receipt)
    metadata = {key: catalog[key] for key in ("visits", "chapterMeshBindings", "registeredAcquisitions", "standaloneRoutes")}
    decision_path = receipt["closeoutDecision"]
    decision = read(repo_file(repo, decision_path))
    registry = AssetRegistry.discover(repo)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        stage = Path(scratch)
        materialize_player(baseline_release, BASELINE, stage / "previous", clean_export=True)
        before = stage / "previous/ultrasound-player"
        public = stage / "player"
        prepare_discovery(repo, before, public, stage / "routes.json")
        for name in standalone_files(metadata["standaloneRoutes"], decision):
            target = public / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(before / name, target)
        worked = public / "worked"
        shutil.copytree(before / "worked", worked)
        for name in ("anatomy-pose.js", "anatomy-poses.json", "pose-exports.json"):
            shutil.copyfile(public / name, worked / name)
        for weights in (public / "geometry").glob("*.u8"):
            (worked / "geometry").mkdir(exist_ok=True)
            shutil.copyfile(weights, worked / "geometry" / weights.name)
        shutil.copyfile(repo / "packages/ultrasound-runtime/worked_slicer/slicer-registered.js",
                        worked / "cases/organs/slicer-registered.js")
        for visit in VISITS:
            migrate_visit(repo, worked, registry, visit)
        freeze_playback(repo, worked, public, output, metadata, decision=decision_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reseal(Path(__file__).resolve().parents[3], args.baseline_release.resolve(), args.output.resolve())
