"""Replay the separate native left and right screening iliac display meshes."""

import argparse
from hashlib import sha256
from pathlib import Path

from build_abdomen import mesh_from_mask
from build_aortic_screening import PINS
from build_study import volume

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
SIDES = ("left", "right")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--side", choices=SIDES, action="append")
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    (revision,) = record["revisions"]
    ports = {port["id"]: port for port in revision["exports"]}
    args.work.mkdir(parents=True)
    for side in args.side or SIDES:
        name = f"iliac_artery_{side}"
        port = ports[name.replace("_", "-")]
        mask = volume(args.case / "segmentations" / f"{name}.nii.gz", PINS[name], "u1")
        packed = mesh_from_mask(mask, (117, 237))
        digest = sha256(packed).hexdigest()
        if (digest, len(packed)) != (port["sha256"], port["bytes"]):
            raise ValueError(
                f"{side}: replay does not match the retained screening display identity"
            )
        output = args.work / f"{port['id']}.mesh"
        with output.open("xb") as stream:
            stream.write(packed)
        print(f"{digest}  {len(packed)} bytes  {output}")


if __name__ == "__main__":
    main()
