"""Repack the pinned bilateral Duplex neck atlas without changing its native RAS coordinates."""

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from prepare_scenes import mesh_bytes
from skin_display import exterior_mesh

from assetkit.recipe_inputs import load_recipe_asset

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]


def checked_bytes(path: Path, sha256: str) -> bytes:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError(f"Source identity differs: {path}")
    return raw


def rebuild(atlas_path: Path, output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"Choose a fresh output directory: {output}")
    record = load_recipe_asset(OWNER / "asset.record.json")
    (source,) = record["sources"]
    manifest = json.loads(checked_bytes(REPO / source["path"], source["sha256"]))
    for evidence in source["evidence"]:
        checked_bytes(REPO / evidence["path"], evidence["sha256"])
    atlas = json.loads(checked_bytes(atlas_path, manifest["files"]["atlas.json"]))
    if atlas["memberSha256"] != manifest["blendMemberSha256"] or atlas["coordinates"] != "RAS mm":
        raise ValueError("Expected the pinned Z-Anatomy source in RAS millimetres")

    def pack(name: str) -> bytes:
        file = atlas_path.parent / name
        raw = checked_bytes(file, manifest["files"][name])
        with np.load(BytesIO(raw), allow_pickle=False) as mesh:
            return mesh_bytes(mesh["vertices"], mesh["faces"])

    meshes = {name: pack(file) for name, file in atlas["context"].items()}
    meshes["skin-contact"] = pack(atlas["skin"])
    meshes["skin-display"] = exterior_mesh(meshes["skin-contact"])
    (revision,) = record["revisions"]
    if meshes.keys() != {row["id"] for row in revision["exports"]}:
        raise ValueError("Rebuilt inventory differs from the registered revision")
    for export in revision["exports"]:
        raw = meshes[export["id"]]
        if (hashlib.sha256(raw).hexdigest(), len(raw)) != (export["sha256"], export["bytes"]):
            raise ValueError(f"Rebuilt export identity differs: {export['id']}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        staging = Path(scratch) / "exports"
        staging.mkdir()
        for name, raw in sorted(meshes.items()):
            (staging / f"{name}.mesh").write_bytes(raw)
        staging.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, required=True, help="Pinned extracted atlas.json")
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args()
    rebuild(args.atlas, args.work)


if __name__ == "__main__":
    main()
