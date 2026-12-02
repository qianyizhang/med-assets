"""Replay the exact two discrete teaching exteriors from the authored seven-week fields."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from unittest.mock import patch

from build_early_pregnancy import FIELDS, mesh_for
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def replay(spec):
    slot = spec["slot"]
    field, lower, upper, step = FIELDS[slot]
    if (field.__name__, list(lower), list(upper), step) != (
        slot,
        spec["lowerMm"],
        spec["upperMm"],
        spec["sourcePitchMm"],
    ):
        raise ValueError(f"Changed authored sampling recipe for {slot}")
    with patch.dict(FIELDS, {slot: (field, lower, upper, spec["exportPitchMm"])}):
        data = mesh_bytes(*mesh_for(slot))
    triangles = unpack_from("<II", data)[1]
    actual = {**identity(data), "triangles": triangles}
    if actual != spec["identity"]:
        raise ValueError(f"Exact authored replay differs for {slot}: {actual}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for both reconstructed ports")
    args = parser.parse_args()
    ledger = json.loads((HERE / "inputs.json").read_bytes())
    for source, expected in ledger["sources"].items():
        if identity((ROOT / source).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {source}")
    bodies = [(spec["path"], replay(spec)) for spec in ledger["exports"]]
    args.output.mkdir(parents=True)
    for path, data in bodies:
        target = args.output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print(f"{path}: {identity(data)}")


if __name__ == "__main__":
    main()
