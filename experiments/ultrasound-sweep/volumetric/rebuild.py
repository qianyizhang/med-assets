"""Reconstruct the registered v0.3 volume before browser capture."""

import argparse
import subprocess
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import gestation
import mid_pregnancy

from med_assets.artifacts import repo_file
from med_assets.ultrasound.ledger import digest, encode, read
from sites.workbench.validation.raster import Raster
from sites.workbench.volumetric import RegionalBundle

ROOT = Path(__file__).resolve().parents[3]
SOURCE = "7b786194ce0c7a858db33827a7b213d0576df16cf2e4de06f7bcf161ae13e22b"
PLAN = "d259c89791b76c73550f0b678c04d284e78e4afcc1c55e9af9763c744684ba6d"
GENERATOR = "cf33cbbce56f37e45bd7ef1a1d2c5fbef0f767b5"
UNSEALED = "18df22de04930eb96d850360bb76222cfb3f1485baeda7384f6673ad09798902"


def clean_revision():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    revision = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        raise ValueError("Rebuild in a clean checkout")
    return revision


def controls(plan, root):
    raw = plan.read_bytes()
    if digest(raw) != PLAN:
        raise ValueError("Different opening plan")
    images = {}
    for row in read(raw)["cases"]:
        item = row["images"][0]
        data = repo_file(root, item["src"]).read_bytes()
        if digest(data) != item["digest"]:
            raise ValueError(f"Different opening for {row['source']}")
        images[row["source"]] = data
    return images


def claim(data):
    return dict(sha256=digest(data), bytes=len(data))


def assemble(source, openings, folder):
    manifest = deepcopy(source.manifest)
    renderer = ROOT / "packages/ultrasound-runtime/volumetric/fidelity"
    pins = "".join(digest(p.read_bytes()) for p in sorted(renderer.glob("*.js")))
    manifest.update(fidelity=3, renderer=digest((manifest["renderer"] + pins).encode()))
    writes = {}
    for preset in manifest["presets"]:
        preset.pop("finding", None)
        preset["prior"] = preset.pop("capture")
        preset["disposition"] = "candidate-partial"
        view = preset["id"]
        if view == "aaa-indeterminate--anterior-distal-attempt":
            preset["interruptedReceiver"] = True
        if view in openings:
            name = f"{preset['regionId']}/round4/{view}.png"
            data = openings[view]
            writes.setdefault(preset["regionId"], {})[name] = data
            preset["reviewOpening"] = dict(path=name, sha256=digest(data))

    raster = Raster()
    for region in manifest["regions"]:
        rid = region["id"]
        updates = writes.get(rid, {})
        if rid in gestation.RECIPES or rid == mid_pregnancy.MID:
            stem = region["volumeStem"]
            control = stem
            if rid in gestation.RECIPES:
                control = rid + "/issued.usvol"
                for suffix in (".bin", ".json"):
                    updates[control + suffix] = source.read(stem + suffix)
                build = gestation.rebuild
            else:
                build = mid_pregnancy.rebuild
            region["variants"].append(
                dict(
                    id="issued-control",
                    volumeStem=control,
                    displayMeshes=deepcopy(region["displayMeshes"]),
                )
            )
            updates.update(build(source, region, raster))
        slots = [region, *region["variants"]]
        meshes = {m["path"] for slot in slots for m in slot["displayMeshes"]}
        meshes.update(p for slot in slots for p in slot.get("skinMeshes", []))
        files = region["payloads"]
        for name in list(files):
            if name.endswith(".mesh") and name not in meshes:
                del files[name]
        files.update({name: claim(data) for name, data in updates.items()})
        for name in files:
            dest = repo_file(folder, name, exists=False)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(updates[name] if name in updates else source.read(name))

    # Reproduce the historical identity only for an exact match. Report this checkout separately.
    raw = encode(dict(manifest, generatorRevision=GENERATOR))
    if digest(raw) != UNSEALED:
        raise ValueError(f"Different registered volume: {digest(raw)}")
    (folder / "manifest.json").write_bytes(raw)
    RegionalBundle(folder)


def rebuild(bundle, plan, inputs, output):
    if output.resolve().is_relative_to(bundle.resolve()):
        raise ValueError("Keep the rebuilt study outside the installed bundle")
    if output.exists() or output.is_symlink():
        raise ValueError("Choose an unused local output directory")
    revision = clean_revision()
    source = RegionalBundle(bundle)
    if source.digest != SOURCE:
        raise ValueError("Unexpected installed bundle")
    images = controls(plan, inputs)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "volume"
        staged.mkdir(mode=0o700)
        assemble(source, images, staged)
        if clean_revision() != revision or output.exists() or output.is_symlink():
            raise ValueError("Checkout or output changed during replay")
        staged.rename(output)
    print("Rebuilt", UNSEALED, "from checkout", revision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument(
        "--inputs", type=Path, required=True, help="Root of local paths in the plan"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rebuild(args.bundle, args.plan, args.inputs, args.output)
