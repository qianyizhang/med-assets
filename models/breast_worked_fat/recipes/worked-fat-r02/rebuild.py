"""Cap small seams on the dominant HRA fat shell of each worked breast view."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from anatomy_pose import posed_vertices
from assetkit.registry import AssetRegistry, ExportRef
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DONOR = ExportRef(
    asset="anatomy:authored:breast-ultrasound",
    revision="fat-shared-r01",
    export="breast-fat",
)
POSE = "breast-supine-r01"
NATIVE_MM = 1.5
MAX_SEAM_SPAN_MM = 1.7
MAX_INWARD_FRAGMENT_VOLUME_MM3 = 0.01
EXPORTS = {
    "right-survey-fat": (POSE, 1),
    "left-survey-fat": (POSE, -1),
    "left-focused-fat": (None, -1),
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
        if diameter > MAX_SEAM_SPAN_MM:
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


def signed_volume(points, faces):
    center = points[np.unique(faces)].mean(axis=0, dtype=float)
    triangles = points[faces].astype(float) - center
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    return float(np.einsum("ij,ij->i", triangles[:, 0], normals).sum() / 6 * NATIVE_MM**3)


def remove_seam_fragments(points, faces):
    """Drop only isolated cap pairs and inward tetrahedra at the seam scale."""
    _, links, _, _ = edges(faces)
    graph = coo_matrix((np.ones(len(links)), links.T), shape=(len(points), len(points)))
    _, labels = connected_components(graph, directed=False)
    groups = labels[faces[:, 0]]
    clean = np.ones(len(faces), dtype=bool)
    fragments = []
    for label in np.unique(groups):
        selected = groups == label
        patch = faces[selected]
        volume = signed_volume(points, patch)
        unique_faces = np.unique(np.sort(patch, axis=1), axis=0)
        if len(patch) == 2 and len(unique_faces) == 1:
            kind = "duplicate-cap-pair"
        elif len(patch) == 4 and -MAX_INWARD_FRAGMENT_VOLUME_MM3 <= volume < 0:
            kind = "small-inward-tetrahedron"
        else:
            if volume <= MAX_INWARD_FRAGMENT_VOLUME_MM3:
                raise ValueError("Unexpected nonpositive or sub-resolution shell component")
            continue
        span = float(np.linalg.norm(np.ptp(points[patch].reshape(-1, 3), axis=0)) * NATIVE_MM)
        if span > MAX_SEAM_SPAN_MM:
            raise ValueError("A detached seam fragment exceeds the local cap bound")
        fragments.append({"kind": kind, "faces": len(patch), "spanMm": span, "signedVolumeMm3": volume})
        clean[selected] = False
    if len(np.unique(groups[clean])) != 1:
        raise ValueError("The repaired sided shell must have one outward connected component")
    used, remap = np.unique(faces[clean], return_inverse=True)
    return points[used], remap.reshape(-1, 3), fragments


def join_folded_seam(points, faces):
    """Remove opposite copies of a seam triangle and weld its coincident tips."""
    _, aliases = np.unique(points, axis=0, return_inverse=True)
    unordered = np.sort(aliases[faces], axis=1)
    _, groups, counts = np.unique(unordered, axis=0, return_inverse=True, return_counts=True)
    pairs = np.flatnonzero(counts == 2)
    if np.any(counts > 2):
        raise ValueError("A folded seam has more than two coincident faces")
    mapping = np.arange(len(points))
    keep = np.ones(len(faces), dtype=bool)
    for pair in pairs:
        selected = groups == pair
        triangle, opposite = faces[selected]
        first = np.setdiff1d(triangle, opposite)
        second = np.setdiff1d(opposite, triangle)
        # Both other vertices belong to the same indexed shared edge.
        if len(first) != 1 or len(second) != 1 or aliases[first[0]] != aliases[second[0]]:
            raise ValueError("Coincident seam faces lack a shared edge and matching tips")
        if np.linalg.norm(np.ptp(points[triangle], axis=0)) * NATIVE_MM > MAX_SEAM_SPAN_MM:
            raise ValueError("A folded seam extends beyond the local cap bound")
        if mapping[second[0]] != second[0] or mapping[first[0]] != first[0]:
            raise ValueError("Folded seam repairs overlap")
        mapping[second[0]] = first[0]
        keep[selected] = False
    used, remap = np.unique(mapping[faces[keep]], return_inverse=True)
    return points[used], remap.reshape(-1, 3), len(pairs)


def closed_links(faces):
    direction, links, ids, counts = edges(faces)
    if not np.all(counts == 2):
        raise ValueError("Repaired shell still has an open or nonmanifold edge")
    if np.any(np.bincount(ids, weights=np.where(direction[:, 0] < direction[:, 1], 1, -1))):
        raise ValueError("Repaired shell has inconsistent edge winding")
    return links


def validate_shell(points, faces):
    links = closed_links(faces)
    _, point_aliases = np.unique(points, axis=0, return_inverse=True)
    geometric_faces = np.sort(point_aliases[faces], axis=1)
    if len(np.unique(geometric_faces, axis=0)) != len(faces):
        raise ValueError("Repaired shell repeats an unordered face")
    triangles = points[faces].astype(float)
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    if not np.all(np.any(normals != 0, axis=1)):
        raise ValueError("Repaired shell has a degenerate face")
    if split_touching_fans(points, faces)[2]:
        raise ValueError("Repaired shell still has a disconnected vertex fan")
    graph = coo_matrix((np.ones(len(links)), links.T), shape=(len(points), len(points)))
    if connected_components(graph, directed=False, return_labels=False) != 1:
        raise ValueError("Repaired shell must remain one connected component")
    volume = signed_volume(points, faces)
    if volume <= MAX_INWARD_FRAGMENT_VOLUME_MM3:
        raise ValueError("Repaired shell must retain meaningful positive outward volume")
    return volume, len(points) - len(links) + len(faces)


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
    closed_links(packed)
    points, packed, separated = split_touching_fans(vertices[used], packed)
    points, packed, fragments = remove_seam_fragments(points, packed)
    points, packed, folded = join_folded_seam(points, packed)
    volume, euler = validate_shell(points, packed)
    return mesh_bytes(points, packed), {
        "volumeMm3": volume, "sourceFaces": len(source), "removedFaces": len(source) - len(intact),
        "newFaces": len(caps), "triangleCount": len(packed), "maxLoopDiameterMm": max_span,
        "retainedSourceVerticesUnchanged": True, "separatedTouchingFans": separated,
        "removedSeamFragments": fragments, "components": 1, "eulerCharacteristic": euler,
        "removedFoldedSeamPairs": folded,
    }


def regenerate(output):
    registry = AssetRegistry.load_records(ROOT, ["models/breast_ultrasound/asset.record.json"])
    resolved = registry.require_export(DONOR)
    path, pin = resolved.local_path, resolved.pin
    if path is None:
        raise ValueError("The Worked fat recipe requires a hydrated native donor")
    raw = path.read_bytes()
    if len(raw) != pin.bytes or sha256(raw).hexdigest() != pin.sha256:
        raise ValueError("Native Worked fat donor differs from its exact pin")
    native, faces = decode_mesh(raw, str(path))
    supine = posed_vertices(
        registry, {"ref": DONOR.model_dump(), "pose": POSE, "sha256": pin.sha256}, native
    ).astype("<f4")
    output.mkdir(parents=True, exist_ok=False)
    evidence = {}
    for name, (pose, side) in EXPORTS.items():
        points = native if pose is None else supine
        mesh, check = build(points, faces, side)
        (output / f"{name}.mesh").write_bytes(mesh)
        evidence[name] = check | {
            "sourceRevision": DONOR.revision, "sourcePose": pose,
            "sha256": sha256(mesh).hexdigest(), "bytes": len(mesh),
        }
    (output / "geometry.json").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    regenerate(parser.parse_args().output)
