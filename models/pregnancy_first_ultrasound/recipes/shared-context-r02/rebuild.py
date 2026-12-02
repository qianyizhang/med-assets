"""Replay the exact authored first-trimester cord in unchanged maternal scene units."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from pregnancy_anatomy import FIELDS, mesh_for
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for the recovered export")
    args = parser.parse_args()
    ledger = json.loads((HERE / "inputs.json").read_bytes())
    for path, expected in ledger["sources"].items():
        if identity((ROOT / path).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {path}")

    spec = ledger["export"]
    slot = spec["slot"]
    field, lower, upper, step = FIELDS[slot]
    if [field.__name__, list(lower), list(upper), step] != spec["fieldSampling"]:
        raise ValueError(f"Authored sampling recipe changed: {slot}")
    body = mesh_bytes(*mesh_for(slot))
    actual = identity(body) | {"triangles": unpack_from("<II", body)[1]}
    if actual != spec["identity"]:
        raise ValueError(f"Exact authored replay differs for {slot}: {actual}")
    args.output.mkdir(parents=True)
    (args.output / Path(spec["path"]).name).write_bytes(body)
    print(f"{spec['path']}: {actual}")


if __name__ == "__main__":
    main()
