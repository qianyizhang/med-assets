"""Apply the skin owner's shared protected contraction to one anterior fit."""

import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    route, *paths = sys.argv[sys.argv.index("--") + 1 :]
    control, poses, output = map(Path, paths)
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    saved = inputs["sweeps"][route]
    frames = json.loads(poses.read_bytes())
    script = ("const sweep = " + json.dumps(frames, separators=(",", ":")) + ";\n").encode()
    if sha256(script).hexdigest() != saved["acquisitionFiles"]["sweep.js"]:
        raise ValueError(f"Saved poses differ from the exact {route} sweep")
    donor = ROOT / inputs["registeredDonors"][0]["path"]
    shared = runpy.run_path(str(HERE.parent / "s1233-liver-fit-r01/reduce.py"))
    shared["reduce_torso"](
        control,
        poses,
        output,
        control_sha256=saved["legacy"]["sha256"],
        donor_path=donor,
        radius_mm=inputs["contact"]["protectionRadiusMm"],
    )


if __name__ == "__main__":
    main()
