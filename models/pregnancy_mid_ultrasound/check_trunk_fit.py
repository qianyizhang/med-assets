"""Check the coupled 20-week drafts, including pairs that share a single vertex."""

import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
import pymeshlab
from owner_inputs import load_scene
from scipy.sparse import csr_matrix, triu


def require(ok, context):
    if not ok:
        raise ValueError(context)


def sha(raw):
    return sha256(raw).hexdigest()


def unpack(raw):
    n, m = struct.unpack_from("<II", raw)
    require(len(raw) == 8 + (n + m) * 12, "Invalid mesh")
    points = np.frombuffer(raw, "<f4", 3 * n, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, "<u4", 3 * m, 8 + 12 * n).reshape(-1, 3).astype(np.int32)
    return points, faces


def crossings(v, f, *, witness=False):
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f))
    ms.apply_filter("compute_selection_by_self_intersections_per_face")
    ids = np.flatnonzero(ms.current_mesh().face_selection_array())
    # A marked face may only share a seam. Require an interior edge penetration
    # independently before describing any crossing as transverse.
    triangles = v[f]
    lo, hi = triangles[ids].min(axis=1), triangles[ids].max(axis=1)
    i, j = np.nonzero(
        np.triu(((lo[:, None] <= hi[None, :]) & (hi[:, None] >= lo[None, :])).all(axis=2), 1)
    )

    def penetrates(x, y):
        edges = triangles[x]
        delta = np.roll(edges, 1, axis=1) - edges
        a, b, c = triangles[y].transpose(1, 0, 2)
        e1, e2 = (b - a)[:, None], (c - a)[:, None]
        h = np.cross(delta, e2)

        def dot(x, y):
            return (x * y).sum(axis=-1)

        det = dot(e1, h)
        s = edges - a[:, None]
        q = np.cross(s, e1)
        with np.errstate(divide="ignore", invalid="ignore"):
            u, w, d = dot(s, h) / det, dot(q, delta) / det, dot(e2, q) / det
            eps = 1e-8
            return (
                (abs(det) > 1e-10)
                & (u > eps)
                & (w > eps)
                & (u + w < 1 - eps)
                & (d > eps)
                & (d < 1 - eps)
            ).any(axis=1)

    # Some filters skip all adjacent triangles. Test every pair sharing one
    # indexed vertex as an independent control.
    x, y = ids[i], ids[j]
    hits = penetrates(x, y) | penetrates(y, x)
    pairs = set(zip(x[hits].tolist(), y[hits].tolist(), strict=True))
    result: dict[str, int | list[list[int]]] = dict(flagged=len(ids), transversePairs=len(pairs))
    if witness:
        incidence = csr_matrix(
            (np.ones(f.size, dtype=np.int8), f.ravel(), np.arange(0, f.size + 1, 3)),
            shape=(len(f), len(v)),
        )
        adjacent = triu(incidence @ incidence.T, k=1, format="coo")
        x, y = adjacent.row[adjacent.data == 1], adjacent.col[adjacent.data == 1]
        for offset in range(0, len(x), 16000):
            a, b = x[offset : offset + 16000], y[offset : offset + 16000]
            hits = penetrates(a, b) | penetrates(b, a)
            pairs.update(zip(a[hits].tolist(), b[hits].tolist(), strict=True))
        result["pairs"] = [list(p) for p in sorted(pairs)]
        result["sharedVertexPairs"] = sum(bool(set(f[a]) & set(f[b])) for a, b in pairs)
        result["transversePairs"] = len(pairs)
    return result


def check():
    recipe = json.loads(Path(__file__).with_name("trunk-fit-r02.json").read_bytes())
    changes = recipe["parts"]
    checked = set()
    context = {}
    for group in ("mid-chest", "mid-thigh"):
        before, original = load_scene(group)
        after, repaired = load_scene(group, corrected=True)
        require(original.keys() == repaired.keys(), f"Different slots in {group}")
        for name in ("bio-fetus", "amniotic-cavity"):
            pair = (original[name], repaired[name])
            require(context.setdefault(name, pair) == pair, f"Different shared {name}")
        for name, raw in original.items():
            if sha(raw) in checked:
                continue
            checked.add(sha(raw))
            vertices, faces = unpack(raw)
            result = crossings(vertices, faces, witness=True)
            if name not in changes:
                require(raw == repaired[name], f"Unrelated edit to {name}")
                require(not result["pairs"] and not result["flagged"], name)
                continue

            change = changes[name]
            require(result["pairs"] == change["crossingPairs"], f"Wrong witnesses for {name}")
            require(result["sharedVertexPairs"] == 2, f"Unexpected crossing count for {name}")
            # Project the penetrating vertex just inside the opposite triangle.
            a, b, c = vertices[faces[change["plane"]]]
            normal = np.cross(b - a, c - a)
            normal /= np.linalg.norm(normal)
            i = change["vertex"]
            distance = (vertices[i] - a) @ normal + 0.0001
            position = (vertices[i] - distance * normal).astype("<f4")
            require(position.tolist() == change["positionMm"], f"Different projection for {name}")
            moved = float(np.linalg.norm(position - vertices[i]))
            require(round(moved, 9) == change["displacementMm"] and moved < 0.012, name)
            clean = crossings(*unpack(repaired[name]), witness=True)
            require(not clean["pairs"] and not clean["flagged"], f"Unresolved crossing in {name}")
            checked.add(sha(repaired[name]))
            print(f"{name}: {moved:.6f} mm, two transverse pairs cleared")

        for key in ["frame", "tissues"]:
            require(before[key] == after[key], f"Unexpected {key} change for {group}")
    require(len(checked) == 30, "Missing draft inputs")
    print(f"Checked {len(checked)} distinct packed surfaces")


if __name__ == "__main__":
    check()
