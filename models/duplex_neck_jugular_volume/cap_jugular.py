"""Close the two native terminal rings for a volumetric lumen mask."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

OWNER = Path(__file__).resolve().parents[1] / "duplex_neck_z_anatomy"


def close_terminal_rings(raw):
    vertex_count, face_count = np.frombuffer(raw, "<u4", count=2)
    vertices = np.frombuffer(raw, "<f4", count=3 * int(vertex_count), offset=8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", offset=8 + vertices.nbytes).reshape(-1, 3)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, inverse, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    if (counts > 2).any():
        raise ValueError("Native jugular has a nonmanifold edge")
    openings = {int(a): int(b) for a, b in edges[counts[inverse] == 1]}
    centers, caps = [], []
    while openings:
        start = min(openings)
        ring = [start]
        while (end := openings.pop(ring[-1])) != start:
            ring.append(end)
        centers.append(vertices[ring].mean(0))
        center = len(vertices) + len(centers) - 1
        caps.extend((b, a, center) for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
    if len(centers) != 2:
        raise ValueError("Expected two native jugular terminal rings")
    vertices = np.vstack([vertices, centers]).astype("<f4")
    faces = np.vstack([faces, caps]).astype("<u4")
    return (
        np.array([len(vertices), face_count + len(caps)], "<u4").tobytes()
        + vertices.tobytes()
        + faces.tobytes()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    owner = json.loads((OWNER / "asset.record.json").read_text())["assets"][0]
    donor = next(port for port in owner["revisions"][0]["exports"] if port["id"] == "right-jugular")
    raw = (OWNER / donor["localPath"]).read_bytes()
    if len(raw) != donor["bytes"] or hashlib.sha256(raw).hexdigest() != donor["sha256"]:
        raise ValueError("Native jugular differs from its exact pin")
    result = close_terminal_rings(raw)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        stream.write(result)
    print(
        hashlib.sha256(result).hexdigest(),
        len(result),
        int(np.frombuffer(result, "<u4", count=2)[1]),
    )


if __name__ == "__main__":
    main()
