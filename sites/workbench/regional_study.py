"""Materialize a separate, deterministic orientation and sweep upgrade of a verified study."""

import argparse
import json
import subprocess
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from sites.workbench.volumetric import RegionalBundle, keyed

HERE = Path(__file__).parent


def anatomy_files(anatomy: dict) -> set[str]:
    return {
        anatomy["volumeStem"] + ".bin",
        anatomy["volumeStem"] + ".json",
        *anatomy.get("skinMeshes", []),
        *(mesh["path"] for mesh in anatomy["displayMeshes"]),
    }


def retire_comparisons(region: dict, presets: list[dict]) -> None:
    """Drop only retired inputs that no retained acquisition or anatomy shares."""
    retired: set[str] = set()
    retained = anatomy_files(region)
    for preset in presets:
        for key in ("prior", "reviewOpening"):
            if image := preset.pop(key, None):
                retired.add(image["path"])
        if capture := preset.get("capture"):
            retained.add(capture["path"])
    variants = []
    for variant in region["variants"]:
        if variant["id"] == "issued-control":
            if any(p.get("variantId") == variant["id"] for p in presets):
                raise ValueError("Saved acquisition requires the issued control")
            retired.update(anatomy_files(variant))
        else:
            variants.append(variant)
            retained.update(anatomy_files(variant))
    region["variants"] = variants
    for name in retired - retained:
        del region["payloads"][name]


def upgrade(source: Path, output: Path) -> str:
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Use a new folder outside the source study")
    bundle = RegionalBundle(source)
    if bundle.manifest["schemaVersion"] != 1:
        raise ValueError("Expected a version 1 study")
    axes = json.loads(
        (
            HERE.parents[1] / "packages/ultrasound-runtime/regional/regional-orientation.json"
        ).read_bytes()
    )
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
        manifest: dict[str, Any] = deepcopy(dict(bundle.manifest))
        manifest["schemaVersion"] = 2
        presets = [*manifest["presets"], *manifest.get("exploratory", [])]
        for region in manifest["regions"]:
            local = [p for p in presets if p["regionId"] == region["id"]]
            retire_comparisons(region, local)
            region["orientation"] = axes[region["id"]]
            region["sweeps"] = [sweeps.pop(p["id"]) for p in local]
            for name in region["payloads"]:
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(bundle.read(name))
        if sweeps:
            raise ValueError("Unbound sweeps")
        (target / "manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
        )
        checked = RegionalBundle(target)
        if checked.manifest != manifest or any(
            bundle.claims[k] != v for k, v in checked.claims.items()
        ):
            raise ValueError("Study payloads or saved presets changed")
        target.rename(output)
        return checked.digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(upgrade(args.source, args.output))
