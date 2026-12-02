"""Measurements for decoded ultrasound comparison geometry in millimetres."""

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from med_assets import mesh_topology

SAMPLE_SPACING_MM = 0.5


def unit_vector(vector):
    return vector / np.linalg.norm(vector)


def cut(triangles, origin, normal):
    signed = (triangles - origin) @ normal
    crosses = (signed.min(axis=1) < 0) & (signed.max(axis=1) >= 0)
    triangles, signed = triangles[crosses], signed[crosses]
    flipped = (signed < 0) != (signed[:, [1, 2, 0]] < 0)
    row, edge = np.nonzero(flipped)
    other = (edge + 1) % 3
    a, b = triangles[row, edge], triangles[row, other]
    fraction = signed[row, edge] / (signed[row, edge] - signed[row, other])
    return (a + (b - a) * fraction[:, None]).reshape(-1, 2, 3)


def outer_outline(segments):
    points, inverse = np.unique(segments.reshape(-1, 3).round(7), axis=0, return_inverse=True)
    edges = inverse.reshape(-1, 2)
    _, labels = mesh_topology.connectivity(edges)
    group = labels[edges[:, 0]]
    lengths = np.linalg.norm(segments[:, 1] - segments[:, 0], axis=1)
    selected = group == np.bincount(group, weights=lengths).argmax()
    degree = np.bincount(edges[selected].ravel(), minlength=len(points))
    if np.any((degree != 0) & (degree != 2)):
        raise ValueError("The largest section outline is not closed")
    return segments[selected], np.unique(group).size


def samples(primitives):
    """Sample segments or triangles on a deterministic lattice at most 0.5 mm apart."""
    edge = primitives - np.roll(primitives, 1, axis=1)
    steps = np.maximum(
        1, np.ceil(np.linalg.norm(edge, axis=2).max(axis=1) / SAMPLE_SPACING_MM).astype(int)
    )
    groups = []
    for n in np.unique(steps):
        ij = (
            [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]
            if primitives.shape[1] == 3
            else [(i, 0) for i in range(n + 1)]
        )
        i, j = np.asarray(ij).T / n
        weights = np.array([1 - i - j, i, j]).T[:, : primitives.shape[1]]
        groups.append(np.einsum("sv,pvc->psc", weights, primitives[steps == n]).reshape(-1, 3))
    return np.unique(np.concatenate(groups).round(9), axis=0)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def segment_delta(points, a, b):
    edge = b - a
    distance = dot(edge, edge)
    fraction = np.divide(
        dot(points - a, edge), distance, out=np.zeros_like(distance), where=distance > 0
    )
    return points - (a + np.clip(fraction, 0, 1)[:, None] * edge)


def squared_distance(points, targets):
    a, b = targets[:, 0], targets[:, 1]
    delta = segment_delta(points, a, b)
    edge_distance = dot(delta, delta)
    if targets.shape[1] == 2:
        return edge_distance
    c = targets[:, 2]
    for start, end in ((b, c), (c, a)):
        delta = segment_delta(points, start, end)
        edge_distance = np.minimum(edge_distance, dot(delta, delta))
    ab, ac = b - a, c - a
    normal = np.cross(ab, ac)
    normal2 = dot(normal, normal)
    ap = points - a
    u = dot(np.cross(ap, ac), normal)
    v = dot(np.cross(ab, ap), normal)
    inside = (normal2 > 0) & (u >= 0) & (v >= 0) & (u + v <= normal2)
    edge_distance[inside] = dot(ap[inside], normal[inside]) ** 2 / normal2[inside]
    return edge_distance


def compare(source, target):
    points = samples(source)
    centers = target.mean(axis=1)
    radii = np.linalg.norm(target - centers[:, None, :], axis=2).max(axis=1)
    tree = cKDTree(centers)
    vertex_tree = cKDTree(np.unique(target.reshape(-1, 3), axis=0))
    chunks = []
    for begin in range(0, len(points), 4096):
        batch = points[begin : begin + 4096]
        upper, _ = vertex_tree.query(batch)
        # A closer primitive must be within its bounding sphere plus the vertex bound.
        candidate = tree.query_ball_point(batch, upper + radii.max() + 1e-8)
        count = np.array([len(ids) for ids in candidate])
        row = np.repeat(np.arange(len(batch)), count)
        ids = np.concatenate(candidate).astype(int)
        distances = squared_distance(batch[row], target[ids])
        minima = np.minimum.reduceat(distances, np.r_[0, np.cumsum(count)[:-1]])
        chunks.append(np.sqrt(minima))
    distances = np.concatenate(chunks)
    worst = distances.argmax()
    return dict(
        p95Mm=float(np.percentile(distances, 95)),
        maxMm=float(distances[worst]),
        maxLocationRasMm=points[worst].tolist(),
        samples=len(points),
    )


def silhouette(dense, candidate, zoom):
    """Compare full projected masks in 24 orthographic views at teaching scale."""
    supersample = 4
    spacing = zoom * supersample
    departures = []
    for angle in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        side = np.array([-np.sin(angle), np.cos(angle), 0])
        for elevation in (0, np.pi / 6):
            up = np.array(
                [
                    -np.cos(angle) * np.sin(elevation),
                    -np.sin(angle) * np.sin(elevation),
                    np.cos(elevation),
                ]
            )
            basis = np.array([side, up])
            projections = [
                np.einsum("tvi,ji->tvj", triangles, basis) * spacing
                for triangles in (dense, candidate)
            ]
            lower = np.floor(np.min([p.min(axis=(0, 1)) for p in projections], axis=0)) - 4
            upper = np.ceil(np.max([p.max(axis=(0, 1)) for p in projections], axis=0)) + 5
            outlines = []
            for projection in projections:
                raster = Image.new("1", tuple((upper - lower).astype(int)))
                draw = ImageDraw.Draw(raster)
                for triangle in np.rint(projection - lower).astype(int).tolist():
                    draw.polygon([tuple(point) for point in triangle], fill=1)
                mask = np.asarray(raster)
                outlines.append(np.argwhere(mask & ~ndimage.binary_erosion(mask)))
            a, b = outlines
            departures.append(max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()))
    return dict(
        views=len(departures),
        pixelsPerMm=zoom,
        supersample=supersample,
        maximumDeparturePx=float(max(departures) / supersample),
    )
