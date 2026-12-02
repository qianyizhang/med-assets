"""Rebuild the static 20-week maternal context ports from authored stock."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from struct import unpack_from

from delivery import decode_mesh
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
REPO = OWNER.parents[1]


def identity(payload):
    return {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}


def mesh_identity(payload):
    return identity(payload) | {"triangles": unpack_from("<II", payload)[1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for the three exact exports")
    args = parser.parse_args()
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    for relative, expected in inputs["sources"].items():
        if identity((REPO / relative).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {relative}")

    reduce = run_path(str(OWNER / "rebuild.py"))["reduce"]
    model = Gestation("mid")
    scale = inputs["millimetresPerSceneUnit"]
    params = inputs["reduction"]
    outputs = {}
    for entry in inputs["exports"]:
        role = entry["role"]
        _, low, high, pitch = model.native_bounds(role)
        bounds = [list(low), list(high)]
        if pitch != entry["stock"]["pitchMm"] or bounds != entry["stock"]["boundsRasMm"]:
            raise ValueError(f"Authored stock extraction changed: {role}")
        original = mesh_bytes(*model.mesh(role))
        if mesh_identity(original) != entry["stock"]["identity"]:
            raise ValueError(f"Authored stock bytes changed: {role}")
        points, faces = decode_mesh(original, role)
        points, faces = reduce(
            model,
            role,
            points.astype(float) * scale,
            faces.astype("int32"),
            params["targetTriangles"],
            params["passes"],
            params["qualityThreshold"],
        )
        payload = mesh_bytes(points / scale, faces)
        actual = mesh_identity(payload)
        if actual != entry["display"]["identity"]:
            raise ValueError(f"Display bytes differ for {role}: {actual}")
        outputs[entry["export"] + ".mesh"] = payload

    args.output.mkdir(parents=True)
    for name, payload in outputs.items():
        (args.output / name).write_bytes(payload)
        print(name, mesh_identity(payload))


if __name__ == "__main__":
    main()
