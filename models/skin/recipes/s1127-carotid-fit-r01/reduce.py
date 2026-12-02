"""Apply the skin owner's approved stored-coordinate contraction to the bilateral carotid fit."""

import json
import runpy
import struct
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def main():
    frozen, output = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    rules = INPUTS["reduction"]
    if sha256(frozen.read_bytes()).hexdigest() != rules["protectedInputSha256"]:
        raise ValueError("Protected carotid topology differs from the reviewed input")
    with np.load(frozen, allow_pickle=False) as archive:
        points = archive["vertices"]
        faces = archive["faces"]
        locked = archive["locked"]
        protected = faces[archive["protectedFaceIds"]]
    owner = runpy.run_path(str(HERE.parent / "s1127-thyroid-bilateral-fit-r01" / "reduce.py"))
    stored = points.astype("<f4").astype("f8")
    reduced, collapse_counts = owner["contract"](
        stored * (INPUTS["voxelMm"] / 1000), faces, locked, stored.tolist(), rules
    )
    if not {tuple(face) for face in owner["oriented"](protected)}.issubset(map(tuple, reduced)):
        raise ValueError("Contraction changed an exact protected oriented face")
    used, inverse = np.unique(reduced, return_inverse=True)
    raw = (
        struct.pack("<II", len(used), len(reduced))
        + points[used].astype("<f4").tobytes()
        + inverse.astype("<u4").tobytes()
    )
    actual = {"sha256": sha256(raw).hexdigest(), "bytes": len(raw), "triangles": len(reduced)}
    if actual != INPUTS["candidate"]:
        raise ValueError("Packed carotid fit differs from the accepted export")
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"candidate": actual, "collapsesByPass": collapse_counts}, indent=2))


if __name__ == "__main__":
    main()
