"""Apply the exact reviewed indexed navigation contraction to both fat placements."""

import json
import runpy
import struct
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def reduce(work):
    method = runpy.run_path(str(ROOT / "models/skin/recipes/navigation-trial/build.py"))
    simplify = method["simplify"]
    simplify.__globals__["PASSES"] = INPUTS["passes"]
    results = {}
    for route, rules in INPUTS["routes"].items():
        frozen = work / f"{route}-protected.npz"
        folder = work / rules["revision"]
        folder.mkdir()
        with np.load(frozen, allow_pickle=False) as payload:
            points = payload["points"]
            faces = payload["faces"]
            locked = payload["locked"]
            protected = payload["protected"]
        selected, passes = simplify(points.astype(float) * 0.0015, faces, locked)
        present = set(map(tuple, selected))
        guard = method["oriented"](faces[protected])
        if not set(map(tuple, guard)).issubset(present):
            raise ValueError(f"Contraction changed a protected {route} face")
        used, renumber = np.unique(selected, return_inverse=True)
        packed = (
            struct.pack("<2I", len(used), len(selected))
            + points[used].astype("<f4").tobytes()
            + renumber.astype("<u4").tobytes()
        )
        actual = {
            "sha256": sha256(packed).hexdigest(),
            "bytes": len(packed),
            "triangles": len(selected),
        }
        if actual != rules["candidate"]:
            raise ValueError(f"The packed {route} mesh differs from the accepted export")
        (folder / "breast-fat.mesh").write_bytes(packed)
        results[route] = actual | {
            "collapsesByPass": passes,
            "protectedFaces": int(protected.sum()),
        }
    (work / "reduction.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    reduce(Path(sys.argv[sys.argv.index("--") + 1]))
