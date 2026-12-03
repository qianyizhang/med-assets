"""Replay the established duplex fork correction on the six pinned atlas inputs."""

import argparse
import json
import os
from io import BytesIO
from pathlib import Path

import numpy as np
from branch_geometry import separate_daughters
from build_survey import closed_tube, load_line, load_mesh
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import install_verified_bytes, verify_bytes

PACKAGE = Path(__file__).resolve().parent
REPO = PACKAGE.parents[1]
SIDES = ("left", "right")
TRUNK = ("cca", "ica", "eca")
MANIFEST_ID = "source:z-anatomy:duplex-atlas"
DONOR_ASSET = "anatomy:z-anatomy:duplex-arteries"


def replay(atlas: Path, record: dict) -> dict[str, bytes]:
    sources = {source["sourceId"]: source for source in record["sources"]}
    manifest_pin = sources[MANIFEST_ID]
    manifest = verify_bytes((REPO / manifest_pin["path"]).read_bytes(), manifest_pin)
    file_pins = json.loads(manifest)["files"]
    outputs = {}
    for side in SIDES:
        meshes = {}
        lines = {}
        for vessel in TRUNK:
            name = f"{side}-{vessel}"
            donor = sources[f"{DONOR_ASSET}@r01:{name}"]
            source_pin = donor["atlasInput"]
            source = atlas / source_pin["file"]
            if file_pins[source.name] != source_pin["sha256"]:
                raise ValueError(f"Extraction input differs from the atlas manifest: {name}")
            raw = verify_bytes(source.read_bytes(), {**source_pin, "path": source.name})
            meshes[vessel] = closed_tube(load_mesh(BytesIO(raw)))
            lines[vessel] = load_line(BytesIO(raw), vessel, side)
            verify_bytes(mesh_bytes(*meshes[vessel]), donor)

        native = meshes.copy()
        fork_parameters = separate_daughters(meshes, lines)
        if not np.array_equal(meshes["cca"][0], native["cca"][0]):
            raise ValueError(f"Correction moved the {side} common carotid")
        if fork_parameters != record["revisions"][0]["branchSeparation"][side]:
            raise ValueError(f"Correction scope differs: {side}")
        for vessel in ("ica", "eca"):
            outputs[f"{side}-{vessel}"] = mesh_bytes(*meshes[vessel])

    for pin in record["revisions"][0]["exports"]:
        verify_bytes(outputs[pin["id"]], pin)
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, help="Pinned extraction directory or CAROTID_ATLAS")
    parser.add_argument("--output", type=Path, help="Fresh directory for a comparison replay")
    args = parser.parse_args()
    atlas = args.atlas or os.environ.get("CAROTID_ATLAS")
    if not atlas:
        parser.error("Supply --atlas or set CAROTID_ATLAS to the pinned extraction directory")

    record = load_recipe_asset(PACKAGE / "asset.record.json")
    outputs = replay(Path(atlas), record)
    destination = args.output or PACKAGE / "exports/r01"
    destination.mkdir(parents=True, exist_ok=args.output is None)
    for pin in record["revisions"][0]["exports"]:
        name = pin["id"]
        install_verified_bytes(outputs[name], destination / f"{name}.mesh", pin)
    print(f"Verified {len(outputs)} corrected carotid exports in {destination}")


if __name__ == "__main__":
    main()
