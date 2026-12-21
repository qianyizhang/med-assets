"""Rebuild the PoC left fibroglandular mantle from the pinned native donors."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

PACKAGE = Path(__file__).resolve().parent
REPO = PACKAGE.parents[2]
sys.path.insert(0, str(REPO / "experiments/ultrasound-sweep"))

from breast_layers import layered_stroma  # noqa: E402
from delivery import decode_mesh  # noqa: E402
from prepare_scenes import mesh_bytes  # noqa: E402


def reflect_to_other_side(vertices, triangles):
    """Reflect across the sagittal plane and preserve outward winding."""
    points = vertices.copy()
    points[:, 0] *= -1
    return points, triangles[:, ::-1]


def checked_bytes(path, expected):
    data = path.read_bytes()
    if len(data) != expected["bytes"] or hashlib.sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError(f"Input differs from its pinned identity: {path}")
    return data


def rebuild(output):
    inputs = json.loads((PACKAGE / "gland-inputs.json").read_text())
    for pin in inputs["implementation"]:
        checked_bytes(REPO / pin["path"], pin)
    parts = {}
    for part, pin in inputs["donors"].items():
        path = REPO / pin["path"]
        raw = checked_bytes(path, pin)
        parts[part] = reflect_to_other_side(*decode_mesh(raw, path))
    # The archived algorithm fits the positive-X side. Return the result to left RAS.
    vertices, triangles = reflect_to_other_side(*layered_stroma(SimpleNamespace(meshes=parts)))
    data = mesh_bytes(vertices, triangles)
    expected = inputs["output"]
    if (
        len(data) != expected["bytes"]
        or len(triangles) != expected["triangles"]
        or hashlib.sha256(data).hexdigest() != expected["sha256"]
    ):
        raise ValueError("Left gland does not reproduce the archived geometry")
    output.mkdir(parents=True, exist_ok=True)
    with (output / "left-gland.mesh").open("xb") as target:
        target.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rebuild(parser.parse_args().output)
