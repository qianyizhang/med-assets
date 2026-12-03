"""Contract unprotected neck triangles in native stored coordinates."""

import json
import runpy
import struct
import sys
from pathlib import Path

import numpy as np

source, poses, output = map(Path, sys.argv[sys.argv.index("--") + 1 :])
root = Path(__file__).resolve().parents[4]
raw = source.read_bytes()
vertex_count, face_count = struct.unpack_from("<II", raw)
vertices = np.frombuffer(raw, "<f4", 3 * vertex_count, 8).reshape(-1, 3).astype(float)
faces = np.frombuffer(raw, "<u4", offset=8 + 12 * vertex_count).reshape(-1, 3)
if len(faces) != face_count:
    raise ValueError("Neck control triangle count differs from its header")
recipes = root / "models/skin/recipes"
rules = json.loads((recipes / "s1127-carotid-fit-r01/inputs.json").read_bytes())["reduction"]
points = []
for frames in json.loads(poses.read_bytes()).values():
    for frame in frames[::3]:
        points.append(frame["contact"])
guard = ((vertices == vertices.min(0)) | (vertices == vertices.max(0))).any(1)
for contact in points:
    guard |= ((vertices - np.array(contact)) ** 2).sum(1) < 24**2
edges, counts = np.unique(
    np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0, return_counts=True
)
guard[edges[counts != 2].ravel()] = True
guard[faces[guard[faces].any(1)].ravel()] = True
owner = runpy.run_path(str(recipes / "s1127-thyroid-bilateral-fit-r01/reduce.py"))
reduced, passes = owner["contract"](vertices * 0.0015, faces, guard, vertices.tolist(), rules)
used, packed_faces = np.unique(reduced, return_inverse=True)
raw = (
    struct.pack("<II", len(used), len(reduced))
    + vertices[used].astype("<f4").tobytes()
    + packed_faces.astype("<u4").tobytes()
)
output.write_bytes(raw)
print("triangles", len(reduced), "bytes", len(raw), "collapses", passes)
