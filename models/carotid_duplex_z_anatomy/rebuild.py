"""Replay the ten native, terminal-capped artery meshes in the duplex atlas frame."""

import argparse
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import unpack_from

from build_survey import closed_tube, load_mesh
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def check_identity(raw, claim, label):
    if (sha256(raw).hexdigest(), len(raw)) != (claim["sha256"], claim["bytes"]):
        raise ValueError(f"Pinned identity differs: {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", required=True, type=Path, help="Pinned extraction directory")
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    args = parser.parse_args()

    record = load_recipe_asset(HERE / "asset.record.json")
    sources = {source["sourceId"]: source for source in record["sources"]}
    manifest_ref = sources["source:z-anatomy:duplex-atlas"]
    manifest_raw = (REPO / manifest_ref["path"]).read_bytes()
    check_identity(manifest_raw, manifest_ref, manifest_ref["path"])
    manifest = json.loads(manifest_raw)
    atlas_path = args.atlas / "atlas.json"
    atlas_raw = atlas_path.read_bytes()
    if sha256(atlas_raw).hexdigest() != manifest["files"][atlas_path.name]:
        raise ValueError(f"Pinned extraction index differs: {atlas_path}")
    atlas = json.loads(atlas_raw)

    (revision,) = record["revisions"]
    outputs = {}
    for port in revision["exports"]:
        part = port["id"]
        side, vessel = part.split("-", 1)
        source = sources[f"source:z-anatomy:duplex-{part}"]
        npz = args.atlas / atlas["sides"][side]["arteries"][vessel]
        if source["sha256"] != manifest["files"][npz.name]:
            raise ValueError(f"Owner and atlas source identities differ: {npz.name}")
        npz_raw = npz.read_bytes()
        check_identity(npz_raw, source, npz)
        packed = mesh_bytes(*closed_tube(load_mesh(BytesIO(npz_raw))))
        check_identity(packed, port, part)
        if unpack_from("<2I", packed)[1] != port["triangles"]:
            raise ValueError(f"Pinned triangle count differs: {part}")
        outputs[part] = packed

    args.work.mkdir(parents=True)
    for part, packed in outputs.items():
        output = args.work / f"{part}.mesh"
        output.write_bytes(packed)
        print(f"{sha256(packed).hexdigest()}  {len(packed)} bytes  {output}")


if __name__ == "__main__":
    main()
