"""Replay registered mandibular acoustic occlusion on the native Duplex geometry."""

from hashlib import sha256
from pathlib import Path

import numpy as np
from build_study import unit
from build_survey import as_kernel, load_line, scan_pose
from delivery import decode_mesh
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

FIELD_WIDTH_MM = 27
GATE_LENGTH_MM = 1.2
FRAME_COUNT = 29
SAVED_FRAME = 14
GRID_PITCH_MM = 0.25
GRID_SCALE = 1 / GRID_PITCH_MM
# The left mandibular body and ramus cover both audited insonation windows.
BARRIER_MIN_MM = (-53, -1, 1531)
BARRIER_MAX_MM = (-38, 36, 1565)
WINDOWS = {
    "left-distal-ica": (84, 55),
    "left-distal-ica-retry": (105, 40),
}
TARGET_Z_MM = 1582


def triangles(mesh):
    return mesh[0][mesh[1]].astype(np.float64)


def ray_hits(tris, origin, beam):
    """Intersect the signed line with actual source triangles in physical millimetres."""
    start = tris[:, 0]
    edge1 = tris[:, 1] - start
    edge2 = tris[:, 2] - start
    normal = np.cross(beam, edge2)
    determinant = np.einsum("ij,ij->i", edge1, normal)
    keep = np.flatnonzero(np.abs(determinant) > 1e-9)
    offset = origin - start[keep]
    u = np.einsum("ij,ij->i", offset, normal[keep]) / determinant[keep]
    remaining = np.cross(offset, edge1[keep])
    v = np.einsum("ij,j->i", remaining, beam) / determinant[keep]
    distance = np.einsum("ij,ij->i", edge2[keep], remaining) / determinant[keep]
    valid = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
    return np.unique(np.round(distance[valid], 10))


def target(line, level):
    ascending = line[: np.argmax(line[:, 2]) + 1]
    if not np.all(np.diff(ascending[:, 2]) > 0):
        raise ValueError("Expected an ascending native left ICA centerline at the saved target")
    return np.array([np.interp(level, ascending[:, 2], values) for values in ascending.T])


def pose(skin_kernel, center, tangent, azimuth, elevation, field_depth=None):
    yaw, tilt = np.radians([azimuth, elevation])
    beam = unit([np.sin(yaw) * np.cos(tilt), -np.cos(yaw) * np.cos(tilt), np.sin(tilt)])
    width = unit(-tangent + float(tangent @ beam) * beam)
    contact = scan_pose(skin_kernel, center, width, beam)
    depth = float((center - contact) @ beam)
    return dict(
        contact=contact.tolist(),
        width=width.tolist(),
        beam=beam.tolist(),
        fieldWidthMm=FIELD_WIDTH_MM,
        fieldDepthMm=int(np.ceil(depth + 12)) if field_depth is None else field_depth,
    )


def rasterize_surface(mesh):
    """Keep a thin source-derived acoustic barrier without filling nonmanifold anatomy."""
    origin = np.asarray(BARRIER_MIN_MM) * int(GRID_SCALE)
    extent = np.asarray(BARRIER_MAX_MM) * int(GRID_SCALE) + 1
    grid = np.indices(tuple(extent - origin), dtype=np.float32)
    grid += origin[:, None, None, None]
    samples = []
    tris = triangles(mesh) * GRID_SCALE
    in_crop = (tris.max(axis=1) >= origin - 1).all(axis=1) & (tris.min(axis=1) <= extent + 1).all(
        axis=1
    )
    for a, b, c in tris[in_crop]:
        subdivisions = max(
            1, int(np.ceil(max(np.linalg.norm(d) for d in (a - b, b - c, c - a)) / 0.35))
        )
        x, y = np.triu_indices(subdivisions + 1)
        u = x / subdivisions
        v = (subdivisions - y) / subdivisions
        samples.append(a + u[:, None] * (b - a) + v[:, None] * (c - a))
    near_tree = cKDTree(np.concatenate(samples))
    sample_grid = np.moveaxis(grid, 0, -1).reshape(-1, 3)
    distances, _ = near_tree.query(sample_grid, distance_upper_bound=0.87)
    volume = np.isfinite(distances).reshape(tuple(extent - origin)).astype("u1")
    return volume, origin


def decoded(path):
    return decode_mesh(path.read_bytes(), path)


def verify_plane(frame, center, skin_tris, display_tris, bone_tris, lumen_tris, barrier, origin):
    contact, width, beam = (np.asarray(frame[key]) for key in ("contact", "width", "beam"))
    fields = np.dot(center - contact, np.stack([width, beam, np.cross(width, beam)]).T)
    if abs(fields[0]) > 1e-7 or abs(fields[2]) > 1e-7:
        raise ValueError("Saved distal target left the registered beam center")
    skin_hits = [ray_hits(tris, contact - 200 * beam, beam) for tris in (skin_tris, display_tris)]
    if any(not len(hits) for hits in skin_hits):
        raise ValueError("Both skin roles must return the incoming ray")
    contact_error = max(abs(hits[0] - 200) for hits in skin_hits)
    if contact_error > 0.5:
        raise ValueError("Both skin roles must confirm first contact")
    distances = np.linspace(0, frame["fieldDepthMm"], int(frame["fieldDepthMm"] * 32) + 1)
    voxels = barrier.astype(float)
    hidden, ray_rows = [], []
    for side in np.linspace(-3, 3, 25):
        ray = contact + side * width
        vessel = ray_hits(lumen_tris, ray, beam)
        relevant = vessel[(vessel >= fields[1] - 8) & (vessel <= fields[1] + 8)]
        if not len(relevant):
            continue
        direct = ray_hits(bone_tris, ray, beam)
        direct = direct[direct > 0]
        locations = (ray + distances[:, None] * beam) * GRID_SCALE - origin
        clear = map_coordinates(voxels, locations.T, order=1, mode="constant", cval=0)
        runtime_hit = np.flatnonzero(clear >= 0.5)
        if (
            not len(direct)
            or not len(runtime_hit)
            or min(relevant) <= max(direct[0], distances[runtime_hit[0]])
        ):
            raise ValueError(f"Distal native lumen could be visible at lateral {side:.2f} mm")
        boundary_error = abs(direct[0] - distances[runtime_hit[0]])
        if boundary_error > 0.5:
            raise ValueError(f"Mandibular first return differs by {boundary_error:.3f} mm")
        ray_rows.append(
            dict(
                lateralMm=float(side),
                nativeBoneMm=float(direct[0]),
                renderedBarrierMm=float(distances[runtime_hit[0]]),
                lumenWallDepthsMm=relevant.tolist(),
            )
        )
        for d in relevant:
            hidden.append((ray + d * beam).tolist())
    if len(ray_rows) < 5:
        raise ValueError("Insufficient independent distal-wall shadow probes")
    middle = next(row for row in ray_rows if row["lateralMm"] == 0)
    walls = middle["lumenWallDepthsMm"]
    if not walls[0] < fields[1] - GATE_LENGTH_MM / 2 < fields[1] + GATE_LENGTH_MM / 2 < walls[-1]:
        raise ValueError("No fully in-lumen gate for the unoccluded control")
    hidden.extend(
        (center + t * beam).tolist() for t in (-GATE_LENGTH_MM / 2, 0, GATE_LENGTH_MM / 2)
    )
    # The positive control uses the exact same wall and gate locations without the barrier.
    return dict(
        contactErrorMm=float(contact_error),
        skinRoleDeltaMm=float(abs(skin_hits[0][0] - skin_hits[1][0])),
        actualRayCount=len(ray_rows),
        rays=ray_rows,
        hiddenSamplesMm=hidden,
        gateBehindBoneByMm=float(fields[1] - middle["nativeBoneMm"]),
        gateInsideControlMm=float(
            min(fields[1] - walls[0], walls[-1] - fields[1]) - GATE_LENGTH_MM / 2
        ),
    )


def limited_windows(atlas: Path, paths, output: Path):
    skin_path, display_path, bone_path, lumen_path = (
        Path(paths[key]) for key in ("skin-contact", "skin-display", "mandible", "left-ica")
    )
    native, display, bone, lumen = map(decoded, (skin_path, display_path, bone_path, lumen_path))
    mesh_tris = [triangles(mesh) for mesh in (native, display, bone, lumen)]
    line = load_line(atlas / "left-ica.npz", "ica", "left")
    center = target(line, TARGET_Z_MM)
    ends = np.array([target(line, TARGET_Z_MM - 1), target(line, TARGET_Z_MM + 1)])
    tangent = unit(ends[1] - ends[0])
    volume, origin = rasterize_surface(bone)
    raw = volume.tobytes(order="F")
    output.write_bytes(raw)
    shadow = dict(file=output.name, origin=origin.tolist(), shape=list(volume.shape))
    scans, proof = {}, {}
    for label, (azimuth, elevation) in WINDOWS.items():
        saved = pose(as_kernel(native), center, tangent, azimuth, elevation)
        samples, frames = [], []
        for step in np.linspace(-1.15, 1.15, FRAME_COUNT):
            current = pose(
                as_kernel(native),
                center,
                tangent,
                azimuth + step,
                elevation + 0.25 * step,
                saved["fieldDepthMm"],
            )
            frames.append(current)
            samples.append(verify_plane(current, center, *mesh_tris, volume, origin))
        scans[label] = dict(
            pose=frames[SAVED_FRAME],
            poseTimeline=dict(
                fields=["contact", "width", "beam"],
                rows=[[f[k] for k in ("contact", "width", "beam")] for f in frames],
            ),
        )
        proof[label] = dict(
            savedAzimuthDeg=azimuth,
            savedElevationDeg=elevation,
            savedBeamAngleDeg=float(
                np.degrees(np.arccos(abs(tangent @ np.asarray(saved["beam"]))))
            ),
            frames=samples,
        )
    return (
        dict(scans=scans, shadow=shadow, gate=center.tolist(), tangentEnds=ends.tolist()),
        dict(
            frame="z-anatomy-duplex",
            gatedTargetMm=center.tolist(),
            nativeMandibleSha256=sha256(bone_path.read_bytes()).hexdigest(),
            barrier=dict(
                shadow, pitchMm=GRID_PITCH_MM, sha256=sha256(raw).hexdigest(), bytes=len(raw)
            ),
            chapters=proof,
        ),
    )
