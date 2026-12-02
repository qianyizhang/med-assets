"""Replay the exact modeled 20-week abdomen and hand ports in maternal coordinates."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def identity(payload):
    return {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for the recovered exports")
    args = parser.parse_args()
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    for path, expected in inputs["sources"].items():
        if identity((REPO / path).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {path}")

    model = Gestation("mid")
    packed = {}
    for entry in inputs["exports"]:
        slot = entry["slot"]
        _, lower, upper, pitch = model.native_bounds(slot)
        observed_sampling = {
            "boundsMm": [list(map(float, lower)), list(map(float, upper))],
            "pitchMm": pitch,
        }
        if observed_sampling != entry["sampling"]:
            raise ValueError(f"Authored sampling changed for {slot}")
        payload = mesh_bytes(*model.mesh(slot))
        observed = identity(payload) | {"triangles": unpack_from("<II", payload)[1]}
        if observed != entry["identity"]:
            raise ValueError(f"Exact authored replay differs for {slot}: {observed}")
        packed[Path(entry["path"]).name] = payload
    args.output.mkdir(parents=True)
    for name, payload in packed.items():
        (args.output / name).write_bytes(payload)
        print(f"{name}: {identity(payload)}")


if __name__ == "__main__":
    main()
