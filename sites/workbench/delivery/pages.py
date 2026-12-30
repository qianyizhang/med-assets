"""Rebuild GitHub Pages from source and an approved public Guides inventory."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys, verify_bytes
from med_assets.viewer import viewer_lock

from ..frontend_bundle import compiled_app
from ..regional_player import REPO
from .candidate import pinned_inputs
from .packs import canonical, digest
from .portable import compile_player, model_notices, player_files

HERE = Path(__file__).parent
# Pin the data-only inventory. The player and Echo Atlas are rebuilt from this checkout.
INVENTORY = "d9e7345686cbc74df1367628ab4bdd5c703a27cf0aa969b43e1673b37d585b56"
ATLAS = REPO / "sites/echo-atlas"


def public_inputs(source: Path, lock: dict) -> dict[str, bytes]:
    receipt = repo_file(source, "inventory.json").read_bytes()
    if digest(receipt) != INVENTORY:
        raise ValueError("Expected the reviewed public inventory")
    files = {}
    for name, expected in json.loads(receipt, object_pairs_hook=unique_keys).items():
        if name != "release.json" and not name.startswith(("media/", "packs/")):
            continue
        if name != "release.json" and not re.fullmatch(
            r"(packs/[0-9a-f]{64}\.bin|media/[0-9a-f]{64}\.(png|jpeg|webp|gif))", name
        ):
            raise ValueError(f"Invalid public input path: {name}")
        raw = repo_file(source, name).read_bytes()
        if digest(raw) != expected:
            raise ValueError(f"Changed public input: {name}")
        files[name] = raw
    if json.loads(files["release.json"], object_pairs_hook=unique_keys).get("candidate") != lock:
        raise ValueError("Public study differs from the approved selection")
    return files


def fetch_viewer(root: Path) -> None:
    for item in viewer_lock(REPO)["resources"]:
        name = item["path"]
        if name == "vendor/LICENSE" or name.startswith("vendor/build/"):
            target = repo_file(root, name, exists=False)
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = subprocess.check_output(
                [
                    "curl",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--retry",
                    "3",
                    "--max-time",
                    "60",
                    "--proto",
                    "=https",
                    item["url"],
                ]
            )
            target.write_bytes(verify_bytes(raw, item))


def build(source: Path, output: Path) -> str:
    source = source.resolve(strict=True)
    output = output.absolute()
    if output.exists() or output != output.resolve() or output.is_relative_to(source):
        raise ValueError("Choose a fresh output directory outside the public inputs")
    lock = pinned_inputs()
    files = public_inputs(source, lock)
    subprocess.run(["node", HERE / "selection.mjs"], check=True, stdout=subprocess.DEVNULL)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp)
        viewer = root / "inputs"
        fetch_viewer(viewer)
        dist, notices = compile_player(viewer, root, lock)
        assets = compiled_app(dist, guides_only=True)
        assets["assets/three-LICENSE.txt"] = notices
        files.update(player_files(assets, files["release.json"]))
        for name in ("index.html", "atlas.js", "style.css", "organs.svg", "frames.json"):
            files["echo-atlas/" + name] = repo_file(ATLAS, name).read_bytes()
        files["echo-atlas/credits.txt"] = model_notices()
        site = root / "site"
        site.mkdir()
        for name, raw in files.items():
            target = repo_file(site, name, exists=False)
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(raw)
        receipt = canonical({name: digest(raw) for name, raw in files.items()})
        (site / "inventory.json").write_bytes(receipt)
        pin = digest(receipt)
        subprocess.run(["node", HERE / "verify.mjs", site, "--expect", pin], check=True)
        site.rename(output)
        return pin


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print("Pages inventory SHA-256", build(args.public, args.out))
