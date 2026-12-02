"""Cap small seams on the dominant HRA fat shell of each worked breast view."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
INPUTS = {
    "r03": "412530c67323463878e57600620f59ab2fc8a5b7a36ebc315a2cfbc7f3225de2",
    "r04": "772aca5dfb58fdf3857dab7eb20335bc85764513007c26da33d9652c3767168a",
}
NATIVE_MM = 1.5
EXPORTS = {
    "right-survey-fat": ("r03", 1),
    "left-survey-fat": ("r03", -1),
    "left-focused-fat": ("r04", -1),
}


def edges(faces):
    directed = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    unique, ids, counts = np.unique(np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True)
    return directed, unique, ids, counts


def component(vertices, faces, side):
    _, unique, _, _ = edges(faces)
    graph = coo_matrix((np.ones(len(unique)), unique.T), shape=(len(vertices), len(vertices)))
    _, labels = connected_components(graph, directed=False)
    groups = labels[faces[:, 0]]
    items = np.bincount(groups, weights=(vertices[faces[:, 0], 0] * side > 0))
    selected = faces[groups == items.argmax()]
    if not len(selected) or np.any(vertices[selected, 0] * side <= 0):
        raise ValueError("The dominant side shell crosses the midline or is missing")
    return selected


def patch_boundary(faces):
    original = len(faces)
    for _ in range(6):
        directed, _, ids, counts = edges(faces)
        nonmanifold = np.unique(np.flatnonzero(counts[ids] > 2) // 3)
        if len(nonmanifold):
            faces = np.delete(faces, nonmanifold, axis=0)
            continue
        boundary = directed[counts[ids] == 1]
        incoming = np.bincount(boundary[:, 1], minlength=faces.max() + 1)
        outgoing = np.bincount(boundary[:, 0], minlength=faces.max() + 1)
        branch = np.flatnonzero((incoming != outgoing) | (incoming > 1))
        if len(branch):
            faces = faces[~np.isin(faces, branch).any(axis=1)]
            continue
        if original - len(faces) > 50:
            break
        return faces, boundary
    raise ValueError("Seam repair fell outside the bounded local edits")


def rings(boundary):
    remaining = dict(boundary.tolist())
    while remaining:
        start = min(remaining)
        ring = [start]
        node = remaining.pop(start)
        while node != start:
            ring.append(node)
            node = remaining.pop(node)
        yield ring[::-1]


def orient(a, b, c):
    u, v = b - a, c - a
    return u[0] * v[1] - u[1] * v[0]


def ears(uv):
    winding = np.sign(sum(orient(np.zeros(2), p, q) for p, q in zip(uv, np.roll(uv, -1, axis=0), strict=True)))
    order, facets = list(range(len(uv))), []
    while len(order) > 3:
        for i, b in enumerate(order):
            a, c = order[i - 1], order[(i + 1) % len(order)]
            triangle = (a, b, c)
            if winding * orient(uv[a], uv[b], uv[c]) <= 1e-13:
                continue
            if any(all(winding * orient(uv[x], uv[y], uv[point]) >= -1e-13
                       for x, y in ((a, b), (b, c), (c, a)))
                   for point in order if point not in triangle):
                continue
            facets.append(triangle)
            order.pop(i)
            break
        else:
            return None
    return np.array([*facets, order])


def triangulate(points):
    centered = points - points.mean(axis=0)
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    for projected in (centered @ axes[:2].T, centered[:, :2], centered[:, [0, 2]], centered[:, 1:]):
        candidate = ears(projected)
        if candidate is not None:
            return candidate
    raise ValueError("Seam loop has no local ear triangulation")


def separate_coincident_rims(vertices, faces, boundary):
    duplicates = []
    for ring in rings(boundary):
        _, ids, counts = np.unique(vertices[ring], axis=0, return_inverse=True, return_counts=True)
        duplicates.extend(np.asarray(ring)[counts[ids] > 1])
    if not duplicates:
        return faces, boundary
    return patch_boundary(faces[~np.isin(faces, duplicates).any(1)])


def cap_rims(vertices, boundary):
    spans, caps = [], []
    for ring in rings(boundary):
        points = vertices[ring].astype(float)
        diameter = float(np.linalg.norm(np.ptp(points, axis=0)) * NATIVE_MM)
        if diameter > 1.7:
            raise ValueError(f"Seam exceeds the local cap bound: {diameter:g} mm")
        spans.append(diameter)
        caps.extend(np.asarray(ring)[triangulate(points)])
    return caps, max(spans, default=0)


def split_touching_fans(points, triangles):
    """Separate disconnected cycles at a coincident atlas vertex."""
    adjacency = [dict() for _ in points]
    for face, (a, b, c) in enumerate(triangles.tolist()):
        adjacency[a][b] = (c, face, 0)
        adjacency[b][c] = (a, face, 1)
        adjacency[c][a] = (b, face, 2)
    copies, updated = [], triangles.copy()
    for index, fans in enumerate(adjacency):
        first = True
        while fans:
            start = next(iter(fans))
            node = start
            replacement = index
            if not first:
                replacement = len(points) + len(copies)
                copies.append(points[index])
            while True:
                node, face, column = fans.pop(node)
                updated[face, column] = replacement
                if node == start:
                    break
            first = False
    if copies:
        points = np.concatenate((points, copies))
    return points, updated, len(copies)


def build(vertices, faces, side):
    source = component(vertices, faces, side)
    source_triangles = vertices[source].astype(float)
    vectors = np.cross(source_triangles[:, 1] - source_triangles[:, 0],
                       source_triangles[:, 2] - source_triangles[:, 0])
    good = np.any(vectors != 0, axis=1)
    if not good.all():
        # Reunite coincident vertices only at the zero-area donor faces.
        linked = np.unique(source[~good])
        _, aliases, counts = np.unique(vertices[linked], axis=0, return_inverse=True, return_counts=True)
        mapping = np.arange(len(vertices))
        for key in np.flatnonzero(counts > 1):
            group = linked[aliases == key]
            mapping[group] = group.min()
        normalized = mapping[source[good]]
    else:
        normalized = source
    intact, boundary = patch_boundary(normalized)
    intact, boundary = separate_coincident_rims(vertices, intact, boundary)
    trapped = []
    for ring in rings(boundary):
        points = vertices[ring].astype(float)
        try:
            triangulate(points)
        except ValueError:
            if np.linalg.norm(np.ptp(points, axis=0)) * NATIVE_MM >= .05:
                raise
            trapped.extend(ring)
    if trapped:
        intact, boundary = patch_boundary(intact[~np.isin(intact, trapped).any(1)])
    if len(source) - len(intact) > 60:
        raise ValueError("Seam repair fell outside the bounded local edits")
    caps, max_span = cap_rims(vertices, boundary)
    _, unique, _, counts = edges(np.concatenate((intact, caps)))
    conflicts = unique[counts > 2]
    if len(conflicts):
        adjacent = np.zeros(len(intact), dtype=bool)
        for edge in conflicts:
            adjacent |= np.isin(intact, edge).sum(axis=1) == 2
        intact, boundary = patch_boundary(intact[~adjacent])
        caps, max_span = cap_rims(vertices, boundary)
    if len(source) - len(intact) > 60:
        raise ValueError("Intersecting cap branch exceeded the local repair bound")
    closed = np.concatenate((intact, caps))
    used, remap = np.unique(closed, return_inverse=True)
    packed = remap.reshape(-1, 3)
    direction, _, ids, counts = edges(packed)
    if not np.all(counts == 2):
        raise ValueError("Repaired shell still has an open or nonmanifold edge")
    if np.any(np.bincount(ids, weights=np.where(direction[:, 0] < direction[:, 1], 1, -1))):
        raise ValueError("Repaired shell has inconsistent edge winding")
    points, packed, separated = split_touching_fans(vertices[used], packed)
    triangles = points.astype(float)[packed]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    if not np.all(np.any(normals != 0, axis=1)):
        raise ValueError("Repaired shell has a degenerate face")
    volume = float(np.einsum("ij,ij->i", triangles[:, 0], normals).sum() / 6 * NATIVE_MM**3)
    if volume <= 0:
        raise ValueError("Repaired shell must retain positive outward volume")
    return mesh_bytes(points, packed), {
        "volumeMm3": volume, "sourceFaces": len(source), "removedFaces": len(source) - len(intact),
        "newFaces": len(caps), "triangleCount": len(packed), "maxLoopDiameterMm": max_span,
        "retainedSourceVerticesUnchanged": True, "separatedTouchingFans": separated,
    }


def regenerate(output):
    output.mkdir(parents=True, exist_ok=False)
    info = {}
    for name, (revision, side) in EXPORTS.items():
        path = HERE.parents[2] / "breast_ultrasound" / "exports" / revision / "breast-fat.mesh"
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != INPUTS[revision]:
            raise ValueError(f"Wrong fat donor bytes for {revision}")
        mesh, check = build(*decode_mesh(raw, str(path)), side)
        (output / f"{name}.mesh").write_bytes(mesh)
        info[name] = check | {"sourceRevision": revision, "sha256": sha256(mesh).hexdigest(), "bytes": len(mesh)}
    (output / "geometry.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    regenerate(parser.parse_args().output)
