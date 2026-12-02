"""Run the skin owner's protected contraction on the original gallbladder root fit."""

import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    control, poses, output = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    frames = json.loads(poses.read_bytes())
    script = ("const sweep = " + json.dumps(frames, separators=(",", ":")) + ";\n").encode()
    if sha256(script).hexdigest() != inputs["acquisitionFiles"]["sweep.js"]:
        raise ValueError("Saved poses differ from the exact gallbladder sweep")
    donor = ROOT / inputs["registeredDonors"][0]["path"]
    shared = runpy.run_path(str(HERE.parent / "s1233-liver-fit-r01/reduce.py"))
    shared["reduce_torso"](
        control,
        poses,
        output,
        control_sha256=inputs["legacy"]["sha256"],
        donor_path=donor,
        radius_mm=inputs["contact"]["protectionRadiusMm"],
    )


if __name__ == "__main__":
    main()
