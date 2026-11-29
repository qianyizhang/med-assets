"""Pack lighter display shells from the exact authored right axilla model."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from axilla_anatomy import load_anatomy, shell
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]
SOURCE_RINGS = 31
SOURCE_RING_SIZE = 64


def reduced_shell(vertices):
    rings = vertices[1:-1].reshape(SOURCE_RINGS, SOURCE_RING_SIZE, 3)
    # Sample both ends and the intervening authored contour. Opposite
    # meridians keep the existing long-axis and cross-axis landmarks.
    selected = np.rint(np.linspace(0, SOURCE_RINGS - 1, 25)).astype(int)
    return shell(rings[selected, ::2], vertices[0], vertices[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Pinned HRA female skin v1.3 GLB")
    parser.add_argument("output", type=Path, help="Fresh output directory")
    parser.add_argument(
        "--references", action="store_true", help="Also write the source shells in millimetres"
    )
    args = parser.parse_args()

    reference = json.loads((OWNER / "reference.json").read_bytes())
    for entry in reference["sourceScripts"]:
        if hashlib.sha256((REPO / entry["path"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Modeled source changed: {entry['path']}")
    authored = load_anatomy(args.skin)
    args.output.mkdir(parents=True)
    for port, config in reference["ports"].items():
        vertices, faces = authored.meshes[config["slot"]]
        baseline = mesh_bytes(vertices, faces)
        if (
            len(baseline) != config["previousBytes"]
            or hashlib.sha256(baseline).hexdigest() != config["previousSha256"]
        ):
            raise ValueError(
                f"The authored reference no longer matches the control shell for {port}"
            )
        (args.output / f"{port}.mesh").write_bytes(mesh_bytes(*reduced_shell(vertices)))
        if args.references:
            np.savez(
                args.output / f"{port}-reference.npz",
                vertices=vertices.astype("<f4").astype(float) * VOXEL_MM,
                faces=faces,
            )
    if args.references:
        (args.output / "placement.json").write_text(json.dumps(authored.receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
