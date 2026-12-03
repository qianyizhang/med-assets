"""Reseal duplicate-mesh readers without changing geometry or placement."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from assetkit.registry import AssetRegistry
from assetkit.ultrasound.compact import load_visit
from assetkit.ultrasound.issued_refs import ISSUED_PATHOLOGY_PARTS
from assetkit.ultrasound.pathology import bind_pathology
from assetkit.ultrasound.receipts import read
from assetkit.ultrasound.schema import player_record, visit_data
from med_assets.artifacts import repo_file, verify_payload
from med_assets.ultrasound import load_catalog
from ultrasound_worked import freeze_playback, identity

from .portable import verify_tree
from .reseal_ct import RECORD

# Route index assembled from the exact 21c5e9e4 Discovery and Worked packages.
PREDECESSOR_ROUTES = "47e9d8ebc31b7a7f2e4520eb1c9d6c0fad5827f87bc658d8ef563f29bfaaee8b"
VISITS = {
    "abdomen-renal-obstruction": 1,
    "pregnancy-early-abnormal": 3,
    "pregnancy-early-limited": 5,
    "pregnancy-early-normal": 1,
}


def retarget_visit(repo, worked, row, registry):
    visit = row["id"]
    path = repo / "lessons/ultrasound-anatomy/visits" / visit / "visit.json"
    declaration, _ = load_visit(path)
    current, files = visit_data(declaration, registry)
    expected = player_record(current)
    parts = {part["id"]: part for part in expected["workedSlicer"]["parts"]}
    relative = Path(row["route"]).with_suffix("")
    page = repo_file(worked, f"{relative}-sweep.html")
    prefix, content = page.read_text().split(RECORD)
    embedded, suffix = content.split("</script>", 1)
    record = json.loads(embedded)
    if record["id"] != visit:
        raise ValueError(f"Unexpected Worked visit in {page}")
    changed = 0
    for part in record["workedSlicer"]["parts"]:
        target = parts.get(part["id"])
        if target is None:
            continue
        before = {k: v for k, v in part["ref"].items() if k != "record"}
        after = {k: v for k, v in target["ref"].items() if k != "record"}
        if before == after:
            continue
        if any(part.get(k) != target.get(k) for k in (
            "sha256", "bytes", "file", "meshToVoxel", "pose", "displayOnly", "tissue",
        )):
            raise ValueError(f"Mesh or placement changed for {visit}/{part['id']}")
        path = files[part["id"]]
        verify_payload(path, dict(path=path.relative_to(repo).as_posix(), **{
            key: target[key] for key in ("sha256", "bytes")
        }))
        part["ref"] = target["ref"]
        changed += 1
    if changed != VISITS[visit]:
        raise ValueError(f"Unexpected number of exact export changes in {page}: {changed}")
    data = json.dumps(record, ensure_ascii=False).replace("<", r"\u003c")
    page.write_text(prefix + RECORD + data + "</script>" + suffix)


def verify_companions(repo, worked, scratch):
    cases = repo / "experiments/ultrasound-sweep/cases"
    for group in ("organs", "pregnancy"):
        for consumer in read(cases / group / "consumer.json")["consumers"]:
            case, cid = consumer["case"], consumer["chapter"]
            if consumer.get("presentation") != "pathology-companion" or not any(
                (case, part) in ISSUED_PATHOLOGY_PARTS for part in consumer["scene"]["parts"]
            ):
                continue
            chapter = dict(id=cid, evidenceFrame=consumer["workedFrame"])
            bind_pathology(repo, scratch, {case: [chapter]}, consumer)
            name = f"pathology/scenes/{chapter['pathology']['sceneSha256']}.json"
            if repo_file(worked, name).read_bytes() != repo_file(scratch, name).read_bytes():
                raise ValueError(f"Existing pathology scene changed for {case}/{cid}")


def reseal(repo, predecessor, routes, output):
    if identity(routes)["sha256"] != PREDECESSOR_ROUTES:
        raise ValueError("Use the exact assembled 21c5e9e4 route index")
    verify_tree(predecessor, read(routes))
    package = repo / "experiments/ultrasound-sweep/gallery-worked"
    receipt = read(package / "receipt.json")
    catalog = load_catalog(package, receipt)
    metadata = {key: catalog[key] for key in (
        "visits", "chapterMeshBindings", "registeredAcquisitions", "standaloneRoutes",
    )}
    registry = AssetRegistry.discover(repo)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        directory = Path(temporary)
        player = directory / "ultrasound-player"
        shutil.copytree(predecessor, player)
        worked = player / "worked"
        verify_companions(repo, worked, directory / "companions")
        rows = {row["id"]: row for row in metadata["visits"]}
        for visit in VISITS:
            retarget_visit(repo, worked, rows[visit], registry)
        freeze_playback(repo, worked, player, output, metadata, decision=receipt["closeoutDecision"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predecessor", type=Path)
    parser.add_argument("routes", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reseal(Path(__file__).resolve().parents[3], args.predecessor.resolve(), args.routes.resolve(), args.output.resolve())
