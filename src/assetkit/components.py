"""Match named components before inferring correspondence from geometry."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from itertools import product
from typing import Any

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise


class NamedSurfaces(dict):
    """Keep the viewer's exact node names alongside source IDs from GLB extras."""

    def __init__(self):
        super().__init__()
        self.identities: dict[str, str] = {}
        self.face_indices: dict[str, list[int]] = {}

    def identify(self, name: str, extras: Any) -> None:
        if not isinstance(extras, dict):
            return
        for field in ("source_file_id", "source_object_name", "source_object"):
            key = extras.get(field)
            if isinstance(key, str) and key.strip():
                self.identities[name] = key.strip()
                return


def packed_parts(points, faces, shells: dict[str, int]) -> NamedSurfaces:
    """Name only declared, unambiguous whole shells. Never weld close vertices."""
    if len(set(shells.values())) != len(shells) or sum(shells.values()) != len(faces):
        raise ValueError("Ambiguous or incomplete packed shell counts")
    roots = list(range(len(points)))

    def root(i):
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    indices = faces.tolist()
    for a, b, c in indices:
        anchor = root(a)
        roots[root(b)] = anchor
        roots[root(c)] = anchor
    components = defaultdict(list)
    for i, (a, _, _) in enumerate(indices):
        components[root(a)].append(i)
    if sorted(map(len, components.values())) != sorted(shells.values()):
        raise ValueError("Packed connectivity differs from the named shells")
    result = NamedSurfaces()
    for name, count in shells.items():
        group = next(g for g in components.values() if len(g) == count)
        result[name] = points[faces[group]]
        result.face_indices[name] = group
    return result


# The bilateral parotid source uses underscores in the standalone GLB.
# Normalize only these two registered IDs. identifiers() rejects collisions.
SOURCE_NAMES = {"Parotid_gland.l": "Parotid gland.l", "Parotid_gland.r": "Parotid gland.r"}


def identity(parts: dict, name: str) -> str:
    if isinstance(parts, NamedSurfaces) and name in parts.identities:
        source = parts.identities[name]
        return SOURCE_NAMES.get(source, source)
    # Historical BP3D exports include the file ID before a translated label.
    if match := re.match(r"^(FJ[0-9]+)\s", name):
        return match[1]
    # Restrict Blender suffix removal to explicitly sided source names.
    return re.sub(
        r"(?<=\.[rl])(?:\.\d{3}| candidate| diagnostic)$| \[candidate\]$| source display$", "", name
    )


def identifiers(parts: dict) -> dict[str, str]:
    """Ambiguous aliases are never sufficient evidence for a match."""
    groups = defaultdict(list)
    for name in parts:
        if name != "Surface":
            groups[identity(parts, name)].append(name)
    return {key: names[0] for key, names in groups.items() if len(names) == 1}


def candidates(a: dict, b: dict) -> list[tuple[str, str]]:
    if len(a) == len(b) == 1:
        return [(next(iter(a)), next(iter(b)))]
    x, y = identifiers(a), identifiers(b)
    by_id = [(x[key], y[key]) for key in sorted(x.keys() & y.keys())]
    if by_id:
        return by_id

    # Unidentified, renamed nodes can still match by an unambiguous face count.
    def distinct(parts):
        counts = Counter(map(len, parts.values()))
        return {len(t): name for name, t in parts.items() if counts[len(t)] == 1}

    left, right = distinct(a), distinct(b)
    return [(left[n], right[n]) for n in sorted(left.keys() & right.keys())]


def _oriented(indices):
    # Cyclic changes of the first vertex preserve winding. Sorting all three
    # indices would silently accept inverted faces. Keep repeated faces too.
    return Counter(min((a, b, c), (b, c, a), (c, a, b)) for a, b, c in indices.tolist())


def boundary_counts(a, b) -> list[int]:
    """Count cyclic matches and opposite winding at identical stored positions."""
    left = _oriented_triangles(a)
    right = _oriented_triangles(b)
    reverse = _oriented_triangles(b[:, ::-1])
    return [(left & right).total(), (left & reverse).total()]


def _oriented_triangles(faces):
    return Counter(
        min((a, b, c), (b, c, a), (c, a, b)) for a, b, c in (map(tuple, t) for t in faces.tolist())
    )


def topology(a, b, tolerance: float) -> dict[str, Any]:
    """Diagnose a failed ordered match without accepting ambiguous vertex maps."""
    x, ix = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    y, iy = np.unique(b.reshape(-1, 3), axis=0, return_inverse=True)
    if len(x) != len(y) or len(a) != len(b):
        return dict(
            kind="Different topology", vertices=[len(x), len(y)], triangles=[len(a), len(b)]
        )
    # np.unique assigns the same sorted IDs to identical coordinate sets.
    # A second vertex within tolerance cannot invalidate an exact match.
    if np.array_equal(x, y) and _oriented(ix.reshape(-1, 3)) == _oriented(iy.reshape(-1, 3)):
        return dict(kind="Reordered faces", maxError=0.0)
    # Distinct vertices within a tolerance cell must not be welded. A one-to-one
    # map is required even for a purely diagnostic change of triangulation.
    cells = defaultdict(list)
    for i, key in enumerate(np.floor(x / tolerance).astype(np.int64)):
        cells[tuple(key)].append(i)
    used: set[int] = set()
    mapping = []
    maximum = 0.0
    for point in y:
        u, v, w = np.floor(point / tolerance).astype(np.int64)
        found = []
        for du, dv, dw in product((-1, 0, 1), repeat=3):
            for i in cells.get((u + du, v + dv, w + dw), ()):
                error = float(np.linalg.norm(x[i] - point))
                if error <= tolerance:
                    found.append((i, error))
        if not found:
            return dict(kind="Different positions")
        if len(found) != 1 or found[0][0] in used:
            return dict(kind="Ambiguous vertices")
        index, error = found[0]
        used.add(index)
        mapping.append(index)
        maximum = max(maximum, error)
    left = _oriented(ix.reshape(-1, 3))
    right = _oriented(np.array(mapping)[iy.reshape(-1, 3)])
    diff = left - right
    if not diff:
        return dict(kind="Reordered faces", maxError=maximum)
    reversed_faces = Counter()
    for (p, q, r), count in (right - left).items():
        reversed_faces[min((p, r, q), (r, q, p), (q, p, r))] += count
    reversed_count = sum((diff & reversed_faces).values())
    return dict(
        kind="Reversed winding"
        if reversed_count == sum(diff.values())
        else "Changed triangulation",
        matchedFaces=sum((left & right).values()),
        changedFaces=sum(diff.values()),
        reversedFaces=reversed_count,
        maxError=maximum,
    )
