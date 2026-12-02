"""Apply the frozen Q12 correction to the exact replayed Q10 feet bytes."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import numpy as np
from delivery import decode_mesh

HERE = Path(__file__).resolve().parent


def identity(body):
    return {"sha256": sha256(body).hexdigest(), "bytes": len(body)}


def repair(preimage, stock_body, guard_ids, plan):
    for body, key in [(preimage, "Q10"), (stock_body, "stock"), (guard_ids, "guard")]:
        if identity(body) != plan[key]:
            raise ValueError(f"Q12 {key} identity changed")
    count, triangles = unpack_from("<II", preimage)
    if triangles != 13_000:
        raise ValueError("Q12 repair requires the exact 13,000-face input")
    vertices, faces = decode_mesh(preimage, "Q10")
    stock, stock_faces = decode_mesh(stock_body, "stock")
    guard = np.array([int(row) for row in guard_ids.splitlines()])
    guarded = set(map(tuple, stock[np.unique(stock_faces[guard])]))
    new = bytearray(preimage)
    for key, row in plan["moves"].items():
        index = int(key)
        offset = 8 + 12 * index
        if not (0 <= index < count) or tuple(vertices[index]) in guarded:
            raise ValueError(f"Forbidden movement on corner {index}")
        if preimage[offset : offset + 12].hex() != row["beforeHex"]:
            raise ValueError(f"Q12 corner preimage mismatch at {index}")
        new[offset : offset + 12] = bytes.fromhex(row["afterHex"])
    moved, indices = decode_mesh(new, "Q12")
    if preimage[8 + 12 * count :] != new[8 + 12 * count :] or not np.array_equal(indices, faces):
        raise ValueError("Q12 changed packed topology")
    if set(np.flatnonzero(np.any(moved != vertices, axis=1))) != set(map(int, plan["moves"])):
        raise ValueError("Q12 changed an unlisted corner or lost a planned displacement")
    return new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--preimage", type=Path, default=HERE.parent / "q10-feet/trial/mid/feet.mesh"
    )
    parser.add_argument("--stock", type=Path, default=HERE.parent / "stock/feet.mesh")
    parser.add_argument("--guards", type=Path, default=HERE.parent / "q10-feet/guard-faces.txt")
    args = parser.parse_args()
    plan = json.loads((HERE / "repair-plan.json").read_bytes())
    packed = repair(
        args.preimage.read_bytes(), args.stock.read_bytes(), args.guards.read_bytes(), plan
    )
    args.output.mkdir(parents=True)
    (args.output / "feet.mesh").write_bytes(packed)
    print(identity(packed), flush=True)


if __name__ == "__main__":
    main()
