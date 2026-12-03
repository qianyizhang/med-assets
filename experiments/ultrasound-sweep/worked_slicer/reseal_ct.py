"""Reseal shared CT display exteriors from the verified preceding Gallery release."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from assetkit.registry import AssetRegistry
from assetkit.ultrasound.compact import load_visit
from assetkit.ultrasound.receipts import read
from assetkit.ultrasound.schema import visit_data
from med_assets.artifacts import repo_file, source_path
from med_assets.ultrasound import load_catalog
from ultrasound_worked import freeze_playback

from .portable import materialize_player

PREDECESSOR = {
    "s1127": "eb83489f8cb909b77a055f58cd7c7309cb624d04ae6bcc831be1398d574ba781",
    "s1233": "10387b04165d97e777ece7b78b6c00eead1cc3d376f2c83f4af5b109a39ec850",
}
RECORD = '<script id="record" type="application/json">'


def update_visit(worked, catalog_row, declaration, registry, subject):
    expected, files = visit_data(declaration, registry)
    relative = Path(catalog_row["route"]).with_suffix("")
    page = repo_file(worked, f"{relative}-sweep.html")
    prefix, content = page.read_text().split(RECORD)
    embedded, suffix = content.split("</script>", 1)
    old = json.loads(embedded)
    if old["id"] != expected["id"]:
        raise ValueError(f"Unexpected Worked visit in {page}")
    old_config, new_config = (doc["workedSlicer"] for doc in (old, expected))
    old_rows = [
        row
        for row in old_config["parts"]
        if row["ref"]["asset"] == "anatomy:bp3d:skin"
        and row["ref"]["revision"].startswith(subject + "-")
        and row["ref"]["export"] == "torso"
    ]
    (new,) = [
        row
        for row in new_config["parts"]
        if row["ref"]["revision"] == subject + "-shared-r01" and row["ref"]["export"] == "torso"
    ]
    if not old_rows or not all(row["displayOnly"] for row in [*old_rows, new]):
        raise ValueError(f"Expected display-only CT exterior in {page}")
    media = (
        worked
        / "cases"
        / source_path(declaration["owner"])
        / source_path(old_config["mediaRoot"].rstrip("/"))
    )
    retired = {repo_file(media, row["file"], exists=False) for row in old_rows}
    target = repo_file(media, new["file"], exists=False)
    shutil.copyfile(files[new["id"]], target)
    old_config["parts"] = [
        new if row is old_rows[0] else row
        for row in old_config["parts"]
        if row is old_rows[0] or row not in old_rows
    ]
    replacements = {row["id"] for row in old_rows}
    for chapter in old_config["chapters"]:
        for field in ("parts", "requiredParts"):
            if field in chapter:
                chapter[field] = list(
                    dict.fromkeys(
                        new["id"] if part in replacements else part for part in chapter[field]
                    )
                )
    data = json.dumps(old, ensure_ascii=False).replace("<", r"\u003c")
    page.write_text(prefix + RECORD + data + "</script>" + suffix)
    return retired, target


def reseal(repo, subject, release, output):
    package = repo / "experiments/ultrasound-sweep/gallery-worked"
    receipt = read(package / "receipt.json")
    catalog = load_catalog(package, receipt)
    metadata = {
        key: catalog[key]
        for key in ("visits", "chapterMeshBindings", "registeredAcquisitions", "standaloneRoutes")
    }
    registry = AssetRegistry.discover(repo)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "predecessor"
        materialize_player(release, PREDECESSOR[subject], stage, clean_export=True)
        player = stage / "ultrasound-player"
        worked = player / "worked"
        retired, active = set(), set()
        for row in metadata["visits"]:
            path = repo / "lessons/ultrasound-anatomy/visits" / row["id"] / "visit.json"
            if not path.is_file():
                continue
            declaration, _ = load_visit(path)
            if any(
                part["ref"]["revision"] == subject + "-shared-r01"
                for part in declaration["record"]["workedSlicer"]["parts"]
            ):
                old, new = update_visit(worked, row, declaration, registry, subject)
                retired.update(old)
                active.add(new)
        if not active:
            raise ValueError(f"No Worked reader for {subject}")
        for path in retired - active:
            path.unlink(missing_ok=True)
        # The standalone release owns the new torso bytes. All other geometry
        # backing used by the predecessor remains available during the reseal.
        export = registry.resolve_export("anatomy:bp3d:skin", subject + "-shared-r01", "torso")
        if export is None:
            raise ValueError(f"Missing shared {subject} exterior")
        geometry = export[2]
        shutil.copyfile(repo / geometry.path, player / "geometry" / f"{geometry.sha256}.mesh")
        freeze_playback(
            repo, worked, player, output, metadata, decision=receipt["closeoutDecision"]
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subject", choices=PREDECESSOR)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reseal(
        Path(__file__).resolve().parents[3],
        args.subject,
        args.release.resolve(),
        args.output.resolve(),
    )
