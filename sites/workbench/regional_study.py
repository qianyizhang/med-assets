"""Materialize a separate, deterministic orientation and sweep upgrade of a verified study."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from sites.workbench.volumetric import RegionalBundle, keyed

HERE = Path(__file__).parent


def upgrade(source: Path, output: Path) -> str:
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Use a new folder outside the source study")
    bundle = RegionalBundle(source)
    if bundle.manifest["schemaVersion"] != 1:
        raise ValueError("Expected a version 1 study")
    axes = json.loads((HERE / "app/src/regional-orientation.json").read_bytes())
    if missing := bundle.regions.keys() - axes.keys():
        raise ValueError(f"Unauthored regional orientation: {sorted(missing)}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        target = work / "study"
        target.mkdir()
        data = work / "paths.json"
        subprocess.run(["node", HERE / "author-sweeps.mjs", bundle.root, data], check=True)
        sweeps = keyed(json.loads(data.read_bytes()))
        manifest = json.loads((bundle.root / "manifest.json").read_bytes())
        manifest["schemaVersion"] = 2
        presets = [*manifest["presets"], *manifest.get("exploratory", [])]
        for region in manifest["regions"]:
            region["orientation"] = axes[region["id"]]
            region["sweeps"] = [
                sweeps.pop(p["id"]) for p in presets if p["regionId"] == region["id"]
            ]
        if sweeps:
            raise ValueError("Unbound sweeps")
        for name in bundle.claims:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(bundle.root / name, path)
        (target / "manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
        )
        checked = RegionalBundle(target)
        if checked.claims != bundle.claims or checked.presets != bundle.presets:
            raise ValueError("Study payloads or saved presets changed")
        target.rename(output)
        return checked.digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(upgrade(args.source, args.output))
