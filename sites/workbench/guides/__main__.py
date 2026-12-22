"""Serve the three-region prototype on loopback with a verified, read-only study."""

import argparse
from pathlib import Path

from med_assets.artifacts import repo_file
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.ledger import digest, encode, read
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.qualification import REPO, VIEWER, Workbench, image_type, serve
from sites.workbench.volumetric import RegionalBundle

HERE = Path(__file__).parent
REGIONS = {"abdomen-s1233", "echo-thorax", "pregnancy-mid"}


def mount(build: Path, inputs: Path, study: Path, filling: Path, media: Path) -> Workbench:
    volume = RegionalBundle(study)
    registration = read((HERE.parent / "app/src/cardiac.json").read_bytes())
    if volume.digest != registration["bundle"] or REGIONS - volume.regions.keys():
        raise ValueError("Use the registered cardiac study with all three regions")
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
        if preset["regionId"] not in REGIONS:
            continue
        reference = preset["registration"].get("reference")
        if not isinstance(reference, dict):
            continue
        key = reference.get("primaryClinical")
        record = sources.get(key)
        if not record or record["kind"] != "clinical":
            continue
        # A source can be a ZIP or contact sheet. Use the pinned individual frame.
        pin = record["blobSha256"]
        path = repo_file(media, pin) if pin != record["sha256"] else repo_file(REPO, record["path"])
        data = path.read_bytes()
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "inputs", "study", "filling", "media"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--port", type=int, default=8866)
    args = parser.parse_args()
    serve(mount(args.build, args.inputs, args.study, args.filling, args.media), args.port)
