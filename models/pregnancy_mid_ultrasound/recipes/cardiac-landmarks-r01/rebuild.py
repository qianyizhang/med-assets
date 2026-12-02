"""Replay authored 20-week cardiac and thoracic orientation exports in the maternal sweep frame."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from delivery import decode_mesh
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def identity(body):
    return {"sha256": sha256(body).hexdigest(), "bytes": len(body)}


def mesh_identity(body):
    return identity(body) | {"triangles": unpack_from("<II", body)[1]}


def replay(repo, plan, output):
    for path, expected in plan["sources"].items():
        if identity((repo / path).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {path}")
    model = Gestation("mid")
    exports = {}
    for row in plan["exports"]:
        part = row["slot"]
        _, low, high, pitch = model.native_bounds(part)
        if {"boundsMm": [list(low), list(high)], "pitchMm": pitch} != row["sampling"]:
            raise ValueError(f"Authored sampling changed: {part}")
        stock = mesh_bytes(*model.mesh(part))
        if mesh_identity(stock) != row["stock"]:
            raise ValueError(f"Authored replay differs: {part}")
        data = stock
        if row["targetTriangles"] is not None:
            from models.pregnancy_mid_ultrasound.rebuild import reduce

            points, faces = decode_mesh(stock, part)
            native_mm = points.astype(float) * 1.5
            vertices, triangles = reduce(
                model, part, native_mm, faces, row["targetTriangles"], 0, 0.3
            )
            data = mesh_bytes(vertices / 1.5, triangles)
        if "identity" in row and mesh_identity(data) != row["identity"]:
            raise ValueError(f"Candidate replay differs: {part}")
        exports[Path(row["path"]).name] = data
    output.mkdir(parents=True)
    for name, data in exports.items():
        (output / name).write_bytes(data)
        print(f"{name}: {mesh_identity(data)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    replay(REPO, json.loads((HERE / "inputs.json").read_bytes()), args.output)


if __name__ == "__main__":
    main()
