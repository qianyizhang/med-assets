"""Replay the reviewed 20-week cord from its unchanged authored field."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def identity(payload):
    return {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for the exact display export")
    args = parser.parse_args()
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    for relative, expected in inputs["sources"].items():
        if identity((ROOT / relative).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {relative}")

    sampling = inputs["sampling"]
    authored = Gestation("mid")
    if (
        authored.cord_path.tolist() != inputs["authored"]["pathRasMm"]
        or authored.cord_radii.tolist() != inputs["authored"]["radiiMm"]
    ):
        raise ValueError("Authored cord path or radius changed")
    if identity(mesh_bytes(*authored.mesh("cord"))) != inputs["stock"]["identity"]:
        raise ValueError("Original cord identity changed")

    class DisplayCord(Gestation):
        def native_bounds(self, name):
            field, lower, upper, pitch = super().native_bounds(name)
            if (
                name != "cord"
                or pitch != sampling["baselinePitchMm"]
                or lower.tolist() != sampling["lowerRasMm"]
                or upper.tolist() != sampling["upperRasMm"]
            ):
                raise ValueError("Authored cord extraction bounds changed")
            return field, lower, upper, sampling["candidatePitchMm"]

    payload = mesh_bytes(*DisplayCord("mid").mesh("cord"))
    actual = identity(payload) | {"triangles": unpack_from("<II", payload)[1]}
    if actual != inputs["display"]["identity"]:
        raise ValueError(f"The display export differs from the reviewed bytes: {actual}")
    args.output.mkdir(parents=True)
    (args.output / "cord.mesh").write_bytes(payload)
    print(actual)


if __name__ == "__main__":
    main()
