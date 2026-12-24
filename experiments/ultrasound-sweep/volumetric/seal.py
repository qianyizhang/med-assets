"""Reproduce the registered candidate only from a matching browser capture."""

import argparse
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from rebuild import ROOT, UNSEALED, claim, clean_revision

from med_assets.artifacts import repo_file
from med_assets.ultrasound.qualification.ledger import digest, read
from sites.workbench.volumetric import RegionalBundle


def metrics(raw):
    with Image.open(BytesIO(raw)) as image:
        if image.format != "PNG" or image.size != (500, 350):
            raise ValueError("Expected a 500 × 350 scan")
        rgba = image.convert("RGBA")
    histogram = rgba.getchannel("R").histogram()
    tissue = sum(histogram[11:])
    clipped = sum(histogram[245:])
    color = sum(
        1
        for r, g, b, a in rgba.get_flattened_data()
        if a != 255 or ((r, g, b) != (7, 11, 16) and (r != g or g != b))
    )
    if not tissue or clipped or color:
        raise ValueError("Empty, clipped or non-grayscale scan")
    return dict(
        sha256=digest(raw),
        pixelSha256=digest(rgba.tobytes()),
        tissue=tissue,
        clipped=clipped,
        color=color,
        peak=rgba.getextrema()[0][1],
        unexpectedColor=color,
    )


def pretty(doc):
    return (json.dumps(doc, indent=2, allow_nan=False) + "\n").encode()


def seal(bundle, scans, output, *, cardiac=False):
    if (
        output.exists()
        or output.is_symlink()
        or any(output.resolve().is_relative_to(root.resolve()) for root in [bundle, scans])
    ):
        raise ValueError("Use a separate new output directory")
    revision = clean_revision()
    registration = read(
        (
            ROOT
            / "packages/ultrasound-runtime/regional"
            / ("cardiac.json" if cardiac else "consolidated.json")
        ).read_bytes()
    )
    source = RegionalBundle(bundle)
    manifest = source.manifest
    receipt = read(repo_file(scans, "browser.json").read_bytes())
    if (
        source.digest != (registration["preCapture"] if cardiac else UNSEALED)
        or receipt["bundle"] != source.digest
        or receipt["renderer"] != manifest["renderer"]
        or set(receipt["captures"]) != set(source.presets)
    ):
        raise ValueError("Capture the full cohort against the registered pre-capture volume")
    expected = registration["bundle"]
    results = []
    directory = output.parent
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as tmp:
        staged = Path(tmp) / "sealed"
        staged.mkdir(mode=0o700)
        for preset in manifest["presets"]:
            view = preset["id"]
            raw = repo_file(scans, view + ".png").read_bytes()
            if digest(raw) != receipt["captures"][view]:
                raise ValueError(f"Changed scan: {view}")
            region = source.regions[preset["regionId"]]
            name = f"{region['id']}/fidelity-captures/{view}.png"
            dest = repo_file(staged, name, exists=False)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
            region["payloads"][name] = claim(raw)
            preset["capture"] = dict(path=name, sha256=digest(raw))
            results.append(dict(preset, imageMetrics=metrics(raw)))

        sealed = pretty(manifest)
        if digest(sealed) != expected:
            raise ValueError("Browser scans differ from the registered candidate")
        for name in source.claims:
            dest = staged / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(source.read(name))
        (staged / "manifest.json").write_bytes(sealed)
        index = dict(
            browser=receipt["browser"],
            renderer=manifest["renderer"],
            views=results,
            empty=[],
            clipped=[],
        )
        (staged / "assessment-index.json").write_bytes(pretty(index))
        RegionalBundle(staged)
        if clean_revision() != revision or output.exists() or output.is_symlink():
            raise ValueError("Checkout or destination changed during capture replay")
        staged.rename(output)
    print("Reproduced", expected, "from checkout", revision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("scans", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cardiac", action="store_true")
    args = parser.parse_args()
    seal(args.bundle, args.scans, args.output, cardiac=args.cardiac)
