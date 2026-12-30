"""Serve the regional guide player on loopback with a verified, read-only study."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import POINTER_PREFIX, repo_file, unique_keys
from sites.workbench.regional_player import (
    SELECTION,
    VIEWER,
    Player,
    check_live,
    image_type,
    player_assets,
    selected_study,
    serve,
)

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


def illustrations(media: Path, pin: str) -> dict[str, str]:
    """Older local installations may omit the entire optional illustration set."""
    manifest = repo_file(media, "illustrations.json", exists=False)
    if not manifest.exists():
        return {}
    data = manifest.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError("Changed guide illustration selection")
    return read(data)


def mount_illustrations(app: Player, refs: dict, media: Path, selection: dict[str, str]):
    for view, pin in selection.items():
        if view not in refs:
            raise ValueError(f"Illustration needs a matching clinical view: {view}")
        data = repo_file(media, pin).read_bytes()
        if sha256(data).hexdigest() != pin or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Changed guide illustration: {view}")
        path = f"illustrations/{view}.png"
        app.assets[path] = data
        refs[view]["illustration"] = "/" + path


def filling_assets(filling: Path) -> dict[str, bytes]:
    raw = repo_file(filling, "filling.json").read_bytes()
    if sha256(raw).hexdigest() != SELECTION["filling"]:
        raise ValueError("Different valve study")
    assets = {"api/filling": raw}
    companion = read(raw)
    for item in [companion["chest"], *companion["valves"]]:
        data = repo_file(filling, item["path"]).read_bytes()
        if sha256(data).hexdigest() != item["fileSha256"]:
            raise ValueError("Changed filling surface or field")
        assets["filling/" + item["path"]] = data
    return assets


def mount(
    build: Path,
    inputs: Path,
    study: Path,
    filling: Path,
    media: Path,
    *,
    guides_only: bool = False,
    references: bool = True,
) -> Player:
    volume = selected_study(study)
    guided = SELECTION
    app = Player(player_assets(build, inputs / VIEWER, volume, guides_only=guides_only), volume)
    app.assets.update(filling_assets(filling))

    if not references:
        app.assets["api/references"] = b"{}"
        return app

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
        path = repo_file(media, pin)
        data = path.read_bytes()
        if data.startswith(POINTER_PREFIX):
            raise ValueError(f"Hydrate {path} or supply the verified reference at {media / pin}")
        if sha256(data).hexdigest() != record["blobSha256"]:
            raise ValueError("Reference image changed for " + view)
        if reference["quality"] == "mismatch":
            continue
        resource = "refs/" + view + "." + image_type(data).split("/")[1]
        app.assets[resource] = data
        refs[view] = {
            k: record[k] for k in ("credit", "license", "licenseUrl", "url", "title", "limits")
        }
        refs[view]["image"] = "/" + resource
        refs[view]["limits"] = reference["limits"]
    mount_illustrations(app, refs, media, illustrations(media, guided["illustrations"]))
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify inputs without serving")
    mode.add_argument(
        "--check-live", action="store_true", help="Verify inputs and compare the running preview"
    )
    args = parser.parse_args()
    if not 0 <= args.port <= 65535 or (args.check_live and args.port == 0):
        parser.error("Use port 1–65535, or 0 to serve on a free port")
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
        parser.error("Missing guide build. Run npm run workbench:build or specify --build.")
    try:
        app = mount(args.build.resolve(), *folders)
        if args.check_live:
            check_live(app, args.port)
            print(f"Verified live Guides and Scanner on port {args.port}")
            return
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    if args.check:
        print("Verified guide study", read(app.assets["api/session"])["volumetric"])
        return
    serve(app, args.port)


if __name__ == "__main__":
    main()
