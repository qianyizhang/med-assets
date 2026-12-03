"""Replay the exact T12–L5 screening display union from the native s1233 label set."""

import argparse
from hashlib import sha256
from pathlib import Path

from build_abdomen import mesh_from_mask
from build_aortic_screening import PINS, VERTEBRAE
from build_study import volume

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    masks = args.case / "segmentations"
    first, *rest = VERTEBRAE
    spine = volume(masks / f"{first}.nii.gz", PINS[first], "u1").copy()
    for level in rest:
        spine |= volume(masks / f"{level}.nii.gz", PINS[level], "u1")
    packed = mesh_from_mask(spine, (117, 237))
    record = load_recipe_asset(HERE / "asset.record.json")
    (revision,) = record["revisions"]
    (port,) = revision["exports"]
    digest = sha256(packed).hexdigest()
    if (digest, len(packed)) != (port["sha256"], port["bytes"]):
        raise ValueError("Spine replay does not match the retained screening display identity")
    args.work.mkdir(parents=True)
    output = args.work / "vertebrae.mesh"
    with output.open("xb") as stream:
        stream.write(packed)
    print(f"{digest}  {len(packed)} bytes  {output}")


if __name__ == "__main__":
    main()
