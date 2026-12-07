"""Load governed packed meshes and rasterize anatomical cross-sections.

The repository's .mesh format stores uint32 vertex/triangle counts, float32
voxel-index vertices and uint32 triangle indices. Coordinates are transformed
using the asset record's RAS affine. This module deliberately does not infer a
patient coordinate frame from mesh bounds.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw


@dataclass(frozen=True)
class PackedMesh:
    vertices_ras_mm: np.ndarray
    faces: np.ndarray
    sha256: str
    source: str


@dataclass(frozen=True)
class MeshSection:
    masks: dict[str, np.ndarray]
    depth_surface_ras_y_mm: float
    plane_ras_x_mm: float
    lateral_center_ras_z_mm: float
    width_mm: float
    depth_mm: float
    pixel_mm: float
    source_hashes: dict[str, str]


def load_packed_mesh(path: str | Path, *, ras_mm_from_voxel: list[list[float]]) -> PackedMesh:
    """Read a governed mesh payload and transform voxel vertices into RAS mm."""
    source = Path(path)
    raw = source.read_bytes()
    if len(raw) < 8:
        raise ValueError(f"Packed mesh is truncated: {source}")
    vertex_count, face_count = struct.unpack_from("<2I", raw)
    expected = 8 + 12 * (vertex_count + face_count)
    if vertex_count < 3 or face_count < 1 or len(raw) != expected:
        raise ValueError(f"Invalid packed mesh size for {source}: {len(raw)} bytes, expected {expected}")
    voxel_vertices = np.frombuffer(raw, dtype="<f4", count=vertex_count * 3, offset=8).reshape(vertex_count, 3)
    faces = np.frombuffer(raw, dtype="<u4", count=face_count * 3, offset=8 + 12 * vertex_count).reshape(face_count, 3)
    if not np.isfinite(voxel_vertices).all() or int(faces.max()) >= vertex_count:
        raise ValueError(f"Packed mesh contains invalid vertices or indices: {source}")
    affine = np.asarray(ras_mm_from_voxel, dtype=np.float64)
    if affine.shape != (4, 4) or not np.isfinite(affine).all():
        raise ValueError("ras_mm_from_voxel must be a finite 4x4 affine")
    homogeneous = np.column_stack((voxel_vertices.astype(np.float64), np.ones(vertex_count)))
    vertices_ras = (homogeneous @ affine.T)[:, :3]
    return PackedMesh(vertices_ras, faces.astype(np.int64), hashlib.sha256(raw).hexdigest(), str(source))


def _triangle_plane_segments(mesh: PackedMesh, plane_x_ras_mm: float, tolerance: float = 1e-8) -> list[np.ndarray]:
    """Intersect triangle faces with an RAS-X plane; return 2D (Z,Y) segments."""
    triangles = mesh.vertices_ras_mm[mesh.faces]
    segments: list[np.ndarray] = []
    for tri in triangles:
        signed = tri[:, 0] - plane_x_ras_mm
        points: list[np.ndarray] = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            da, db = signed[a], signed[b]
            pa, pb = tri[a], tri[b]
            if abs(da) <= tolerance and abs(db) <= tolerance:
                continue
            if abs(da) <= tolerance:
                points.append(pa[[2, 1]])
            elif abs(db) <= tolerance:
                points.append(pb[[2, 1]])
            elif (da < 0 < db) or (db < 0 < da):
                t = da / (da - db)
                p = pa + t * (pb - pa)
                points.append(p[[2, 1]])
        unique: list[np.ndarray] = []
        for point in points:
            if not any(np.linalg.norm(point - other) <= 1e-7 for other in unique):
                unique.append(point)
        if len(unique) == 2 and np.linalg.norm(unique[0] - unique[1]) > 1e-7:
            segments.append(np.stack(unique))
    if not segments:
        raise ValueError(f"Plane X={plane_x_ras_mm:g} mm does not intersect mesh {mesh.source}")
    return segments


def _stitch_contours(segments: list[np.ndarray], quantum_mm: float = 1e-4) -> list[np.ndarray]:
    """Join triangle-plane segments into closed contours using quantized endpoints."""
    def key(point: np.ndarray) -> tuple[int, int]:
        return tuple(np.rint(point / quantum_mm).astype(np.int64).tolist())

    positions: dict[tuple[int, int], np.ndarray] = {}
    adjacency: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for segment in segments:
        a, b = key(segment[0]), key(segment[1])
        if a == b:
            continue
        positions.setdefault(a, segment[0])
        positions.setdefault(b, segment[1])
        adjacency.setdefault(a, []).append(b)
        adjacency.setdefault(b, []).append(a)
    bad = {point: len(neighbors) for point, neighbors in adjacency.items() if len(neighbors) != 2}
    if bad:
        raise ValueError(f"Mesh section is not a closed manifold contour: {len(bad)} bad endpoints")
    unused = {tuple(sorted((point, neighbor))) for point, neighbors in adjacency.items() for neighbor in neighbors}
    contours: list[np.ndarray] = []
    while unused:
        start, current = min(unused)
        chain = [start, current]
        unused.remove(tuple(sorted((start, current))))
        previous = start
        while current != start:
            candidates = [
                neighbor for neighbor in adjacency[current]
                if neighbor != previous and tuple(sorted((current, neighbor))) in unused
            ]
            if not candidates:
                break
            following = candidates[0]
            unused.remove(tuple(sorted((current, following))))
            previous, current = current, following
            if current != start:
                chain.append(current)
            if len(chain) > len(adjacency) + 1:
                raise ValueError("Mesh section contour traversal exceeded vertex count")
        if current != start or len(chain) < 3:
            raise ValueError("Mesh section contains an open or degenerate contour")
        contours.append(np.stack([positions[item] for item in chain]))
    return contours


def _rasterize_contours(contours: list[np.ndarray], *, width_mm: float, depth_mm: float,
                        pixel_mm: float, lateral_center_ras_z_mm: float,
                        depth_surface_ras_y_mm: float) -> np.ndarray:
    """Even-odd fill closed contours into a lateral-by-depth pixel mask."""
    width_px = int(round(width_mm / pixel_mm))
    depth_px = int(round(depth_mm / pixel_mm))
    if width_px < 2 or depth_px < 2:
        raise ValueError("Mesh section FOV must contain at least 2 pixels per axis")
    mask = np.zeros((depth_px, width_px), dtype=bool)
    for contour in contours:
        columns = (contour[:, 0] - (lateral_center_ras_z_mm - width_mm / 2)) / pixel_mm
        rows = (depth_surface_ras_y_mm - contour[:, 1]) / pixel_mm
        polygon = [(int(round(x)), int(round(y))) for x, y in zip(columns, rows, strict=True)]
        layer = Image.new("1", (width_px, depth_px), 0)
        ImageDraw.Draw(layer).polygon(polygon, fill=1)
        mask ^= np.asarray(layer, dtype=bool)
    return mask


def rasterize_mesh_section(mesh: PackedMesh, *, plane_x_ras_mm: float,
                           lateral_center_ras_z_mm: float, width_mm: float,
                           depth_mm: float, pixel_mm: float,
                           depth_surface_ras_y_mm: float | None = None) -> tuple[np.ndarray, float]:
    """Return a 2D mask and anterior-most section Y coordinate in RAS."""
    contours = _stitch_contours(_triangle_plane_segments(mesh, plane_x_ras_mm))
    all_points = np.concatenate(contours)
    surface_y = float(all_points[:, 1].max()) if depth_surface_ras_y_mm is None else float(depth_surface_ras_y_mm)
    mask = _rasterize_contours(
        contours, width_mm=width_mm, depth_mm=depth_mm, pixel_mm=pixel_mm,
        lateral_center_ras_z_mm=lateral_center_ras_z_mm,
        depth_surface_ras_y_mm=surface_y,
    )
    return mask, surface_y


def load_thyroid_mesh_section(*, thyroid_path: str | Path, nodule_path: str | Path,
                              foci_path: str | Path | None,
                              ras_mm_from_voxel: list[list[float]],
                              plane_x_ras_mm: float, lateral_center_ras_z_mm: float,
                              width_mm: float, depth_mm: float, pixel_mm: float,
                              depth_surface_offset_mm: float = 1.5) -> MeshSection:
    """Load governed thyroid/nodule meshes and rasterize one registered view."""
    thyroid = load_packed_mesh(thyroid_path, ras_mm_from_voxel=ras_mm_from_voxel)
    nodule = load_packed_mesh(nodule_path, ras_mm_from_voxel=ras_mm_from_voxel)
    thyroid_mask, surface_y = rasterize_mesh_section(
        thyroid, plane_x_ras_mm=plane_x_ras_mm,
        lateral_center_ras_z_mm=lateral_center_ras_z_mm,
        width_mm=width_mm, depth_mm=depth_mm, pixel_mm=pixel_mm,
    )
    section_surface = surface_y + depth_surface_offset_mm
    nodule_mask, _ = rasterize_mesh_section(
        nodule, plane_x_ras_mm=plane_x_ras_mm,
        lateral_center_ras_z_mm=lateral_center_ras_z_mm,
        width_mm=width_mm, depth_mm=depth_mm, pixel_mm=pixel_mm,
        depth_surface_ras_y_mm=section_surface,
    )
    if not thyroid_mask.any() or not nodule_mask.any():
        raise ValueError("The selected acquisition plane must intersect both thyroid and nodule")
    if np.any(nodule_mask & ~thyroid_mask):
        raise ValueError("The rasterized nodule section extends outside the thyroid section")
    masks = {"thyroid": thyroid_mask, "nodule": nodule_mask}
    hashes = {"thyroid": thyroid.sha256, "nodule": nodule.sha256}
    if foci_path is not None:
        foci = load_packed_mesh(foci_path, ras_mm_from_voxel=ras_mm_from_voxel)
        foci_mask, _ = rasterize_mesh_section(
            foci, plane_x_ras_mm=plane_x_ras_mm,
            lateral_center_ras_z_mm=lateral_center_ras_z_mm,
            width_mm=width_mm, depth_mm=depth_mm, pixel_mm=pixel_mm,
            depth_surface_ras_y_mm=section_surface,
        )
        if foci_mask.any() and np.any(foci_mask & ~nodule_mask):
            raise ValueError("The rasterized echogenic foci extend outside the nodule section")
        masks["foci"] = foci_mask
        hashes["foci"] = foci.sha256
    return MeshSection(
        masks=masks, depth_surface_ras_y_mm=section_surface,
        plane_ras_x_mm=plane_x_ras_mm, lateral_center_ras_z_mm=lateral_center_ras_z_mm,
        width_mm=width_mm, depth_mm=depth_mm, pixel_mm=pixel_mm, source_hashes=hashes,
    )
