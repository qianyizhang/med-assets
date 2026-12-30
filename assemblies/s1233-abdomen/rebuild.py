"""Replay the seven same-case teaching exteriors without opening a film."""

import argparse
import base64
import json
import struct
from pathlib import Path

import numpy as np

from assetkit.blobs import read_verified
from assetkit.recipe_inputs import load_recipe_asset
from assetkit.registry import AssetRegistry, ExportRef

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORGANS = ("pancreas", "liver", "portal_vein", "stomach", "gallbladder", "spleen", "aorta")


def rebuild() -> bytes:
    asset = load_recipe_asset(HERE / "asset.record.json")
    sources = {s["sourceId"]: s for s in asset["sources"]}
    registry = AssetRegistry.discover(ROOT)

    def read(key: str) -> bytes:
        row = sources[key]
        return read_verified(ROOT, row["path"], row["sha256"], row["bytes"])

    reference = json.loads(read("workshop"))["assets"]["liver"]
    affine = np.array(reference["affine"])
    result = {}
    for key in ORGANS:
        row = sources[key]
        buf = read(key)
        if "ref" in row:
            export = registry.require_export(ExportRef.model_validate(row["ref"]))
            grid = export.voxel_grid
            if (
                grid is None
                or grid.case != "s1233"
                or list(grid.shape) != reference["shape"]
                or not np.array_equal(grid.ras_mm_from_voxel, affine)
            ):
                raise ValueError(f"Changed voxel frame for {key}")
            nv, nf = struct.unpack_from("<II", buf)
            if len(buf) != 8 + 12 * (nv + nf):
                raise ValueError(f"Unexpected vertex or triangle count for {key}")
            vertices = np.frombuffer(buf, count=nv * 3, offset=8, dtype="<f4").reshape(nv, 3)
            faces = np.frombuffer(buf, offset=8 + nv * 12, dtype="<u4").reshape(nf, 3)
            vertices = np.einsum("ij,kj->ik", vertices, affine[:3, :3]) + affine[:3, 3]
        else:
            doc = json.loads(buf)
            if doc["source_case"] != "s1233":
                raise ValueError(f"Mixed subject for {key}")
            vertices = np.array(doc["vertices"])
            faces = np.array(doc["faces"])
        # RAS mm to left, superior, anterior. Only voxel-index donors need the affine.
        xyz = (vertices - [0, 175, 335])[:, [0, 2, 1]] * [-1, 1, 1]
        if not (np.abs(xyz).max() < 327 and 0 <= faces.min() <= faces.max() < len(xyz) < 65536):
            raise ValueError(f"Out-of-range display geometry for {key}")
        a, b, c = xyz[faces].transpose(1, 0, 2)
        if np.sum(a * np.cross(b, c)) < 0:
            faces = faces[:, ::-1]
        result[key] = [
            base64.b64encode(np.rint(xyz * 100).astype("<i2").tobytes()).decode(),
            base64.b64encode(faces.astype("<u2").tobytes()).decode(),
        ]
    return json.dumps(result, separators=(",", ":"), allow_nan=False).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    data = rebuild()
    with output.open("xb") as dest:
        dest.write(data)
