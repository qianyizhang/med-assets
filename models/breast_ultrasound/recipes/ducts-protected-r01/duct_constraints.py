"""Frozen source caps, branch junctions, saved cuts and projected overlap weights."""
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
import point_cloud_utils as pcu
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components

from geometry import VOXEL_MM
from rebuild import component_labels

SCALE = 12
TURNING_VIEWS = 24
COVERAGE_RADIUS = 4
MIN_FACE_AREA_NORMAL = 1e-10
PLANE_EPS_MM = 1e-7
AXIAL_STATIONS = 9


def components(points, faces):
    labels = component_labels(points, faces)
    shells = []
    for label in np.unique(labels):
        facets = faces[labels[faces[:, 0]] == label]
        ids, local = np.unique(facets, return_inverse=True)
        xyz = points[ids]
        signs = np.unique(np.sign(xyz[:, 0]))
        if len(signs) != 1 or signs[0] == 0:
            raise ValueError(f"Fixed shell {label} straddles the midline")
        shells.append(Shell(int(label), xyz, local.reshape(-1, 3), int(signs[0]), ids))
    if len(shells) != 44:
        raise ValueError("Expected 44 fixed source envelopes")
    return shells



@dataclass
class Shell:
    label: int
    points: np.ndarray
    faces: np.ndarray
    side: int
    source_ids: np.ndarray



def undirected_edges(faces):
    directed = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, mapped, counts = np.unique(
        np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    if not (counts == 2).all():
        raise ValueError("The fixed source shell is not closed")
    incidents = np.argsort(mapped, kind="stable").reshape(-1, 2) // 3
    return edges, incidents



def packed_mm(points):
    return (points / VOXEL_MM).astype("<f4").astype(float) * VOXEL_MM



def compact_for_pack(shell):
    """Weld exact stored duplicates only. Removed facets have zero packed area."""
    stored = packed_mm(shell.points)
    points, representatives, inverse = np.unique(
        stored, axis=0, return_index=True, return_inverse=True
    )
    faces = inverse[shell.faces]
    ordered = np.sort(faces, axis=1)
    collapsed = (np.diff(ordered, axis=1) == 0).any(axis=1)
    if np.any(np.cross(
        stored[shell.faces[collapsed, 1]] - stored[shell.faces[collapsed, 0]],
        stored[shell.faces[collapsed, 2]] - stored[shell.faces[collapsed, 0]],
    )):
        raise ValueError(f"Packed weld would change source shell {shell.label}")
    kept = faces[~collapsed]
    if len(np.unique(np.sort(kept, axis=1), axis=0)) != len(kept):
        raise ValueError(f"Packed weld would duplicate a facet in source shell {shell.label}")
    if len(np.unique(component_labels(points, kept))) != 1:
        raise ValueError(f"Packed weld would split source shell {shell.label}")
    return (
        Shell(shell.label, points, kept, shell.side, shell.source_ids[representatives]),
        int(collapsed.sum()),
    )



def canonical_face(triangle):
    return tuple(sorted(map(tuple, triangle)))



def authored_caps(stock):
    """The authored cap fans append exactly thirty centers per donor side."""
    points, faces = stock
    centers = np.concatenate([np.flatnonzero(points[:, 0] * side > 0)[-30:] for side in (1, -1)])
    is_cap = np.isin(faces, centers)
    if (is_cap.sum(axis=1) > 1).any() or not (np.bincount(faces[is_cap], minlength=len(points))[centers] >= 3).all():
        raise ValueError("Pinned stock does not have the expected paired cap fans")
    return {canonical_face(triangle) for triangle in packed_mm(points)[faces[is_cap.any(axis=1)]]}



def cut_classes(points, poses):
    offsets = []
    for pose in poses:
        normal = np.cross(pose["width"], pose["beam"])
        local = np.einsum("ij,j->i", (points / VOXEL_MM - pose["contact"]) * VOXEL_MM, normal)
        offsets.append(local > PLANE_EPS_MM)
    return np.column_stack(offsets)



def saved_cut_faces(faces, plane_class):
    signs = plane_class[faces]
    return (signs.any(axis=1) & (~signs).any(axis=1)).any(axis=1)



def axial_junctions(shell, edges, incident):
    """Use adjacent changes in closed loop count to locate source junction bands."""
    points, faces = shell.points, shell.faces
    _, _, basis = np.linalg.svd(points - points.mean(axis=0), full_matrices=False)
    axis = basis[0]
    axis *= np.sign(axis[np.argmax(abs(axis))])
    along = points @ axis
    stations = np.linspace(along.min(), along.max(), AXIAL_STATIONS + 2)[1:-1]
    face_centers = points[faces].mean(axis=1)
    all_groups = []
    for station in stations:
        checks = along[edges] > station
        crossings = edges[checks[:, 0] != checks[:, 1]]
        abutting = incident[checks[:, 0] != checks[:, 1]]
        face_ids, pair = np.unique(abutting, return_inverse=True)
        graph = coo_array((np.ones(len(abutting)), tuple(pair.reshape(-1, 2).T)),
                          shape=(len(face_ids), len(face_ids)))
        _, loops = connected_components(graph, directed=False)
        if len(crossings) == 0 or not (np.bincount(pair.ravel()) == 2).all():
            raise ValueError(f"Shell {shell.label} has no closed section loops at {station} mm")
        all_groups.append([face_ids[loops == group] for group in np.unique(loops)])
    counts = [len(groups) for groups in all_groups]
    transitions = np.flatnonzero(np.diff(counts))
    indices = sorted(set(transitions) | set(transitions + 1))
    selected = []
    influenced = np.zeros(len(faces), dtype=bool)
    for index in indices:
        for loop in all_groups[index]:
            influenced[loop] = True
            centers = face_centers[loop]
            witness = np.argmin(((centers - centers.mean(axis=0)) ** 2).sum(axis=1))
            selected.append(int(loop[witness]))
    return np.unique(selected).astype(int), influenced, counts



def axes():
    for azimuth in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        sine, cosine = np.sin(azimuth), np.cos(azimuth)
        for elevation in (0, np.pi / 6):
            yield np.array([
                [-sine, cosine, 0],
                [-cosine * np.sin(elevation), -sine * np.sin(elevation), np.cos(elevation)],
            ])



def rasters(shells, basis):
    projections = [np.einsum("vi,ji->vj", shell.points, basis) * SCALE for shell in shells]
    lower = np.floor(np.min([xy.min(0) for xy in projections], axis=0)).astype(int) - 4
    upper = np.ceil(np.max([xy.max(0) for xy in projections], axis=0)).astype(int) + 5
    size = tuple(upper - lower)
    pixels = [np.rint(xy - lower).astype(int) for xy in projections]
    coverage = np.zeros(size[::-1], dtype=np.uint8)
    local_masks = []
    for shell, xy in zip(shells, pixels, strict=True):
        start = xy.min(axis=0)
        bounds = xy.max(axis=0) - start + 1
        raster = Image.new("1", tuple(bounds))
        draw = ImageDraw.Draw(raster)
        for triangle in (xy - start)[shell.faces].tolist():
            draw.polygon([tuple(point) for point in triangle], fill=1)
        mask = np.asarray(raster, dtype=bool)
        x, y = start
        coverage[y:y + bounds[1], x:x + bounds[0]] += mask
        local_masks.append((mask, start))
    return projections, pixels, coverage, local_masks



def homogeneous(normal, origin):
    return np.column_stack((normal, -(normal * origin).sum(axis=1)))



def contours(shells, geometric, quadrics, agreements):
    """Weight projected contour planes and all inter-shell overlap neighborhoods."""
    exposed_length = np.zeros(len(shells))
    overlap_length = np.zeros(len(shells))
    for basis in axes():
        projections, pixels, coverage, masks = rasters(shells, basis)
        direction = np.cross(*basis)
        for shell, geometry, q, xy, rounded, (mask, start), agreement in zip(
            shells, geometric, quadrics, projections, pixels, masks, agreements, strict=True
        ):
            edges, incident, normals, face_areas = geometry
            facing = (normals @ direction) >= 0
            order = facing[incident]
            contour = order[:, 0] != order[:, 1]
            index = shell.label
            silhouette_edges = edges[contour]
            projected = xy[silhouette_edges] / SCALE
            tangent = projected[:, 1] - projected[:, 0]
            length = np.linalg.norm(tangent, axis=1)
            valid = length > 1e-8
            if not valid.any():
                continue
            silhouette_edges, tangent, length = silhouette_edges[valid], tangent[valid], length[valid]
            abutting = incident[contour][valid]
            y, x = start[::-1]
            # Work only near this shell's 2D bounds. No depth test can remove a
            # contributing shell from the support here.
            h, w = mask.shape
            y0, x0 = y - COVERAGE_RADIUS, x - COVERAGE_RADIUS
            nearby = coverage[y0:y + h + COVERAGE_RADIUS, x0:x + w + COVERAGE_RADIUS].copy()
            nearby[COVERAGE_RADIUS:COVERAGE_RADIUS + h, COVERAGE_RADIUS:COVERAGE_RADIUS + w] -= mask
            distances = distance_transform_edt(nearby == 0) if nearby.any() else np.full(nearby.shape, np.inf)
            ends = rounded[silhouette_edges]
            samples = np.concatenate((ends, np.rint(ends.mean(axis=1)).astype(int)[:, None, :]), axis=1)
            sx, sy = (samples - np.array([x0, y0])).transpose(2, 0, 1)
            other = (distances[sy, sx] <= COVERAGE_RADIUS).any(axis=1)
            exposed_length[index] += float(length[~other].sum()) / TURNING_VIEWS
            overlap_length[index] += float(length[other].sum()) / TURNING_VIEWS
            projected_normal = np.column_stack((-tangent[:, 1], tangent[:, 0])) / length[:, None]
            plane = homogeneous(projected_normal @ basis, shell.points[silhouette_edges[:, 0]])
            # A contour plane carries one local face area across the viewing
            # set. Projected inter-shell support contributes threefold.
            weight = face_areas[abutting].mean(1) * (1 + 2 * other) / TURNING_VIEWS
            terms = weight[:, None, None] * np.einsum("ni,nj->nij", plane, plane)
            for endpoint in silhouette_edges.T:
                np.add.at(q, endpoint, terms)
                np.add.at(agreement, endpoint, (1 + 2 * other))
    return exposed_length, overlap_length



def select_papilla_contacts(shells, papilla):
    dupe = [np.empty(0, dtype=int) for _ in shells]
    papilla_points, papilla_faces = papilla
    for side in (1, -1):
        side_shells = [shell for shell in shells if shell.side == side]
        candidates = np.concatenate([shell.points for shell in side_shells])
        ids = np.repeat([shell.label for shell in side_shells], [len(shell.points) for shell in side_shells])
        local_ids = np.concatenate([np.arange(len(shell.points)) for shell in side_shells])
        triangles = papilla_faces[(papilla_points[papilla_faces, 0] * side > 0).all(axis=1)].copy()
        distances, _, _ = pcu.closest_points_on_mesh(candidates, papilla_points, triangles)
        minimum = int(np.argmin(distances))
        shell_id, vertex_id = int(ids[minimum]), int(local_ids[minimum])
        dupe[shell_id] = np.flatnonzero((shells[shell_id].faces == vertex_id).any(axis=1))
    return dupe



def source_guards(stock, dense, frames, poses, papilla):
    shells, compacted = zip(*(compact_for_pack(shell) for shell in components(*dense)), strict=True)
    cap_keys = authored_caps(stock)
    papilla_guards = select_papilla_contacts(shells, papilla)
    geometry, quadrics, agreements, locks, planes, rows = [], [], [], [], [], []
    for shell, nearby, zero_area in zip(shells, papilla_guards, compacted, strict=True):
        points, faces = shell.points, shell.faces
        points_round = packed_mm(points)
        signs = cut_classes(points_round, poses)
        exact_cut = saved_cut_faces(faces, signs)
        cap = np.array([canonical_face(triangle) in cap_keys for triangle in points_round[faces]])
        edges, adjacent = undirected_edges(faces)
        anchors, junction, loop_counts = axial_junctions(shell, edges, adjacent)
        delta = points[faces]
        a, b, c = delta.transpose(1, 0, 2)
        normal_cross = np.cross(b - a, c - a)
        area = np.linalg.norm(normal_cross, axis=1)
        if np.any(area < MIN_FACE_AREA_NORMAL):
            raise ValueError(f"Source shell {shell.label} has a degenerate facet")
        normals = normal_cross / area[:, None]
        quadric_planes = homogeneous(normals, a)
        weights = area / 2 * (1 + junction)
        terms = weights[:, None, None] * np.einsum("ni,nj->nij", quadric_planes, quadric_planes)
        matrix = np.zeros((len(points), 4, 4))
        for corner in faces.T:
            np.add.at(matrix, corner, terms)
        locked = np.zeros(len(points), dtype=bool)
        exact_faces = cap | exact_cut
        exact_faces[anchors] = True
        exact_faces[nearby] = True
        locked[faces[exact_faces]] = True
        geometry.append((edges, adjacent, normals, area / 2))
        quadrics.append(matrix)
        agreements.append(np.zeros(len(points), dtype=int))
        locks.append(locked)
        planes.append(signs)
        rows.append({
            "shell": shell.label,
            "side": "right" if shell.side > 0 else "left",
            "sourceFaces": len(faces),
            "sourceVertices": len(points),
            "sourceFacetsCollapsedAtFloat32": zero_area,
            "sourceVertexFirst": int(shell.source_ids.min()),
            "sourceVertexLast": int(shell.source_ids.max()),
            "euler": int(len(points) - len(edges) + len(faces)),
            "areaMm2": float(area.sum() / 2),
            "unchangedStockCapFaces": int(cap.sum()),
            "protectedCutFaces": int(exact_cut.sum()),
            "protectedPapillaFaces": len(nearby),
            "junctionAnchorFaces": len(anchors),
            "sourceAxialLoopCounts": loop_counts,
            "lockedVertices": int(locked.sum()),
            "lockedSourceVertices": [
                int(vertex) for vertex in np.sort(shell.source_ids[locked])
            ],
            "allLockedFaceCount": int(exact_faces.sum()),
        })
    external, overlap = contours(shells, geometry, quadrics, agreements)
    for row, exposed_length, overlap_length, agreement in zip(rows, external, overlap, agreements, strict=True):
        row["exposedContourMm"] = float(exposed_length)
        row["overlapContourMm"] = float(overlap_length)
        row["contourConstrainedVertices"] = int(np.count_nonzero(agreement))
    return (
        {"frames": frames, "shells": rows},
        shells, quadrics, locks, planes,
    )

