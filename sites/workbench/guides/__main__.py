"""Serve the regional guide player on loopback with a verified, read-only study."""

import argparse
from pathlib import Path

from med_assets.artifacts import POINTER_PREFIX, repo_file
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.ledger import digest, encode, read
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.qualification import REPO, VIEWER, Workbench, image_type, serve
from sites.workbench.volumetric import RegionalBundle

HERE = Path(__file__).parent


def mount(build: Path, inputs: Path, study: Path, filling: Path, media: Path) -> Workbench:
    volume = RegionalBundle(study)
    registration = read((HERE.parent / "app/src/cardiac.json").read_bytes())
    guided = read((HERE.parent / "app/src/guided-studies.json").read_bytes())
    if volume.digest != guided["cardiac"]:
        raise ValueError("Use the registered version 2 cardiac study")
    snapshot, paths = assemble(REPO, inputs)
    app = Workbench.mount(build, inputs / VIEWER, encode(qualify(snapshot)), paths, volume)
    raw = repo_file(filling, "filling.json").read_bytes()
    if digest(raw) != registration["filling"]:
        raise ValueError("Different valve study")
    app.assets["api/filling"] = raw
    companion = read(raw)
    for item in [companion["chest"], *companion["valves"]]:
        data = repo_file(filling, item["path"]).read_bytes()
        if digest(data) != item["fileSha256"]:
            raise ValueError("Changed filling surface or field")
        app.assets["filling/" + item["path"]] = data

    catalog = repo_file(inputs, "lessons/ultrasound-anatomy/protocol-views/references.json")
    sources = read(catalog.read_bytes())["sources"]
    refs = {}
    for view, preset in volume.presets.items():
        reference = preset["registration"].get("reference")
        if not isinstance(reference, dict):
            continue
        key = reference.get("primaryClinical")
        record = sources.get(key)
        if not record or record["kind"] != "clinical":
            continue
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
        if digest(data) != record["blobSha256"]:
            raise ValueError("Reference image changed for " + view)
        resource = "refs/" + view + "." + image_type(data).split("/")[1]
        app.assets[resource] = data
        refs[view] = {
            k: record[k] for k in ("credit", "license", "licenseUrl", "url", "title", "limits")
        }
        refs[view]["image"] = "/" + resource
    app.assets["api/references"] = encode(refs)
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
