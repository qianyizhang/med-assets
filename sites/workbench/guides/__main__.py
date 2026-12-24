"""Serve the regional guide player on loopback with a verified, read-only study."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import POINTER_PREFIX, repo_file, unique_keys
from sites.workbench.regional_player import REPO, VIEWER, Player, image_type, player_assets, serve
from sites.workbench.volumetric import RegionalBundle

HERE = Path(__file__).parent


def read(raw: bytes) -> dict:
    return json.loads(raw, object_pairs_hook=unique_keys)


def selected_sources(presets, catalog: Path, pin: str) -> dict:
    sources = read(catalog.read_bytes())["sources"]
    selected = {}
    for preset in presets:
        reference = preset["registration"].get("reference")
        if not isinstance(reference, dict) or not (key := reference.get("primaryClinical")):
            continue
        record = sources.get(key)
        if not record or record["kind"] != "clinical":
            raise ValueError(f"Missing clinical reference: {key}")
        selected[key] = record
    raw = json.dumps(selected, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Changed guide reference catalog")
    return selected


def mount(build: Path, inputs: Path, study: Path, filling: Path, media: Path) -> Player:
    volume = RegionalBundle(study)
    registration = read((HERE.parent / "app/src/cardiac.json").read_bytes())
    guided = read((HERE.parent / "app/src/guided-studies.json").read_bytes())
    if volume.digest != guided["cardiac"]:
        raise ValueError("Use the registered version 2 cardiac study")
    app = Player(player_assets(build, inputs / VIEWER, volume), volume)
    raw = repo_file(filling, "filling.json").read_bytes()
    if sha256(raw).hexdigest() != registration["filling"]:
        raise ValueError("Different valve study")
    app.assets["api/filling"] = raw
    companion = read(raw)
    for item in [companion["chest"], *companion["valves"]]:
        data = repo_file(filling, item["path"]).read_bytes()
        if sha256(data).hexdigest() != item["fileSha256"]:
            raise ValueError("Changed filling surface or field")
        app.assets["filling/" + item["path"]] = data

    catalog = repo_file(inputs, "lessons/ultrasound-anatomy/protocol-views/references.json")
    sources = selected_sources(volume.presets.values(), catalog, guided["references"])
    refs = {}
    for view, preset in volume.presets.items():
        reference = preset["registration"].get("reference")
        if not isinstance(reference, dict):
            continue
        key = reference.get("primaryClinical")
        if not key:
            continue
        record = sources[key]
        # A source can be a ZIP or contact sheet. Use the pinned individual frame.
        pin = record["blobSha256"]
        path = (
            repo_file(media, pin)
            if pin != record["sha256"] or (media / pin).is_file()
            else repo_file(REPO, record["path"])
        )
        data = path.read_bytes()
        if data.startswith(POINTER_PREFIX):
            raise ValueError(f"Hydrate {path} or supply the verified reference at {media / pin}")
        if sha256(data).hexdigest() != record["blobSha256"]:
            raise ValueError("Reference image changed for " + view)
        resource = "refs/" + view + "." + image_type(data).split("/")[1]
        app.assets[resource] = data
        refs[view] = {
            k: record[k] for k in ("credit", "license", "licenseUrl", "url", "title", "limits")
        }
        refs[view]["image"] = "/" + resource
    app.assets["api/references"] = json.dumps(refs, allow_nan=False).encode()
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=HERE / "dist")
    parser.add_argument(
        "--data", type=Path, help="Prepared root with inputs, study, filling and media"
    )
    names = ("inputs", "study", "filling", "media")
    for name in names:
        parser.add_argument("--" + name, type=Path, help=f"Override the {name} directory")
    parser.add_argument("--port", type=int, default=8866)
    parser.add_argument("--check", action="store_true", help="Verify inputs without serving")
    args = parser.parse_args()
    folders = []
    for name in names:
        folder = getattr(args, name)
        if folder is None:
            if args.data is None:
                parser.error(f"Supply --data or --{name} (see sites/workbench/guides/README.md)")
            folder = args.data / name
        if not folder.is_dir():
            parser.error(
                f"Missing {name} directory: {folder} (see sites/workbench/guides/README.md)"
            )
        folders.append(folder.resolve())
    if not (args.build / "index.html").is_file():
        parser.error("Missing guide build. Run npm run guides:build or specify --build.")
    try:
        app = mount(args.build.resolve(), *folders)
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    if args.check:
        print("Verified guide study", read(app.assets["api/session"])["volumetric"])
        return
    serve(app, args.port)


if __name__ == "__main__":
    main()
