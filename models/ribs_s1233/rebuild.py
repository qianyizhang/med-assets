"""Rebuild the retained s1233 rib locators in native voxel indices."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from build_abdomen import FIT_RIBS, PINS, mesh_from_mask, rib_names
from build_study import WORKSHOP, anatomy_surfaces, volume
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
PORTS = {
    "gallbladder": "gallbladder-right-6-10",
    "spleen": "spleen-left-7-12",
    "kidney-right": "kidney-right-9-12",
    "kidney-left": "kidney-left-9-12",
}


def source_ribs(sweep):
    return FIT_RIBS if sweep == "gallbladder" else tuple(rib_names(sweep))


def rebuild(case, sweep):
    masks = case / "segmentations"
    if sweep == "gallbladder":
        # The original full-grid stage applies the step-two contour before packing.
        context = {
            name: volume(masks / f"{name}.nii.gz", WORKSHOP["maskSha256"][name], "u1")
            for name in ("liver", "gallbladder")
        }
        with TemporaryDirectory(prefix="gallbladder-rib-contour-") as staging:
            folder = Path(staging)
            anatomy_surfaces(case, context, folder)
            with np.load(folder / "ribs.npz", allow_pickle=False) as ribs:
                return mesh_bytes(ribs["vertices"], ribs["faces"][:, ::-1])

    names = iter(source_ribs(sweep))
    first = next(names)
    ribs = volume(masks / f"{first}.nii.gz", PINS[first], "u1").copy()
    for name in names:
        ribs |= volume(masks / f"{name}.nii.gz", PINS[name], "u1")
    return mesh_from_mask(ribs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True, help="Pinned public s1233 case")
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    parser.add_argument("--sweep", choices=PORTS, action="append")
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    (revision,) = record["revisions"]
    pins = {row["id"]: row for row in revision["exports"]}
    args.work.mkdir(parents=True)
    for sweep in args.sweep or PORTS:
        port = PORTS[sweep]
        packed = rebuild(args.case, sweep)
        digest = sha256(packed).hexdigest()
        pin = pins[port]
        if (digest, len(packed)) != (pin["sha256"], pin["bytes"]):
            raise ValueError(f"{port}: replay differs from the pinned regional export")
        path = args.work / f"{port}.mesh"
        with path.open("xb") as stream:
            stream.write(packed)
        print(f"{digest}  {len(packed)} bytes  {path}", flush=True)


if __name__ == "__main__":
    main()
