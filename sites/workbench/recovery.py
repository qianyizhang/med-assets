"""Seal and restore private regional inputs. Only declared payloads enter the package."""

import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

from med_assets.artifacts import repo_file, source_path, verify_bytes
from med_assets.viewer import VIEWER, viewer_lock
from sites.workbench.frontend_bundle import APP_DIST, compiled_app
from sites.workbench.guides.__main__ import illustrations, mount, read, selected_sources
from sites.workbench.regional_player import REPO, SELECTION, selected_study

CATALOG = "lessons/ultrasound-anatomy/protocol-views/references.json"


def checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def members(data: Path, builds: Path | None = None):
    inputs = data / "inputs"
    study = data / "study"
    volume = selected_study(study)
    dist = builds or APP_DIST
    mount(dist, inputs, study, data / "filling", data / "media")
    for name in ("manifest.json", *volume.claims):
        yield "study/" + name, repo_file(study, name)
    for path in (".bundle-sha256.json", *compiled_app(dist)):
        yield f"builds/{path}", repo_file(dist, path)
    yield from supporting_files(data, volume.presets.values())


def supporting_files(data: Path, presets):
    """Only the declared viewer, filling control and licensed reference inputs."""
    inputs = data / "inputs"
    for item in viewer_lock(REPO)["resources"]:
        file = repo_file(inputs / VIEWER, item["path"])
        verify_bytes(file.read_bytes(), item)
        yield f"inputs/{VIEWER}/{item['path']}", file
    filling = data / "filling"
    manifest = repo_file(filling, "filling.json")
    yield "filling/filling.json", manifest
    control = read(manifest.read_bytes())
    for item in (control["chest"], *control["valves"]):
        yield "filling/" + item["path"], repo_file(filling, item["path"])
    catalog = repo_file(inputs, CATALOG)
    sources = selected_sources(presets, catalog, SELECTION["references"])
    if read(catalog.read_bytes()) != {"sources": sources}:
        raise ValueError("Recovery requires the selected reference subset only")
    yield "inputs/" + CATALOG, catalog
    images = illustrations(data / "media", SELECTION["illustrations"])
    if images:
        yield "media/illustrations.json", repo_file(data / "media", "illustrations.json")
    for pin in sorted({r["blobSha256"] for r in sources.values()} | set(images.values())):
        yield "media/" + pin, repo_file(data / "media", pin)


def pack(data: Path, output: Path) -> str:
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        path = Path(temp) / "candidate.zip"
        with zipfile.ZipFile(
            path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1
        ) as archive:
            for name, file in members(data):
                archive.write(file, source_path(name))
        path.chmod(0o600)
        digest = checksum(path)
        output.hardlink_to(path)
    return digest


def restore(archive: Path, pin: str, output: Path):
    if output.exists() or output.is_symlink():
        raise ValueError("Restore into a new directory")
    if checksum(archive) != pin:
        raise ValueError("Recovery package digest mismatch")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        data = Path(temp) / "v1"
        data.mkdir(mode=0o700)
        with zipfile.ZipFile(archive) as source:
            for item in source.infolist():
                file = data / source_path(item.filename)
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open("xb") as sink, source.open(item) as raw:
                    shutil.copyfileobj(raw, sink)
            expected = {name for name, _ in members(data, data / "builds")}
            if set(source.namelist()) != expected:
                raise ValueError("Unexpected recovery package contents")
        data.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    save = commands.add_parser("pack")
    save.add_argument("data", type=Path)
    save.add_argument("archive", type=Path)
    load = commands.add_parser("restore")
    load.add_argument("archive", type=Path)
    load.add_argument("sha256")
    load.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "pack":
        print(pack(args.data.resolve(), args.archive))
    else:
        restore(args.archive, args.sha256, args.output)


if __name__ == "__main__":
    main()
