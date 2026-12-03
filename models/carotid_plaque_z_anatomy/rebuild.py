"""Replay an atlas-local eccentric plaque on the corrected native right ICA sector."""

import argparse
import struct
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import install_verified_bytes, verify_bytes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]
RECORD = OWNER / "asset.record.json"
CORRECTED = "anatomy:authored:z-anatomy-carotid-fork@r01:right-ica"
NATIVE = "anatomy:z-anatomy:duplex-arteries@r01:right-ica"
PEAK_Z = 1496.112
PLAQUE_START_Z = 1491.0
PLAQUE_END_Z = 1501.0
DISTAL_REFERENCE_Z = 1501.7
TARGET_RESIDUAL_MM = 2.7


def decode(raw: bytes) -> tuple[np.ndarray, np.ndarray]:
    nv, nf = struct.unpack_from("<II", raw)
    if not nv or not nf or len(raw) != 8 + 12 * (nv + nf):
        raise ValueError("Invalid packed ICA vessel")
    points = np.frombuffer(raw, "<f4", nv * 3, 8).reshape(-1, 3).astype(float)
    triangles = np.frombuffer(raw, "<u4", nf * 3, 8 + 12 * nv).reshape(-1, 3)
    if not np.isfinite(points).all() or triangles.max() >= nv:
        raise ValueError("Invalid ICA triangle or coordinate")
    return points, triangles


def pack(vertices: np.ndarray, faces: np.ndarray) -> bytes:
    return (
        struct.pack("<II", len(vertices), len(faces))
        + vertices.astype("<f4").tobytes()
        + faces.astype("<u4").tobytes()
    )


def refine(mesh: tuple[np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Refine only the local attachment, using shared edge vertices on both sides."""
    vertices, faces = mesh
    refined = list(vertices)
    indices = {}
    triangles = []
    for a, b, c in faces:
        ring = []
        for p, q in ((a, b), (b, c), (c, a)):
            ring.append(p)
            midpoint = (vertices[p] + vertices[q]) / 2
            if PLAQUE_START_Z - 1 < midpoint[2] < PLAQUE_END_Z + 1:
                edge = tuple(sorted((p, q)))
                if edge not in indices:
                    indices[edge] = len(refined)
                    refined.append(midpoint)
                ring.append(indices[edge])
        if len(ring) == 3:
            triangles.append((a, b, c))
            continue
        center = len(refined)
        refined.append((vertices[a] + vertices[b] + vertices[c]) / 3)
        triangles.extend(zip(ring, np.roll(ring, -1), [center] * len(ring), strict=True))
    return np.array(refined), np.array(triangles)


def section(mesh: tuple[np.ndarray, np.ndarray], z: float) -> np.ndarray:
    vertices, faces = mesh
    cells = vertices[faces]
    residual = cells[:, :, 2] - z
    next_residual = np.roll(residual, -1, axis=1)
    crossed = (residual < 0) != (next_residual < 0)
    left, right = cells[crossed], np.roll(cells, -1, axis=1)[crossed]
    dz = residual[crossed]
    points = left + (dz / (dz - next_residual[crossed]))[:, None] * (right - left)
    return points.reshape(-1, 2, 3)


def chord(cut: np.ndarray, x: float) -> tuple[float, float]:
    a, b = cut.transpose(1, 0, 2)
    cross = (a[:, 0] < x) != (b[:, 0] < x)
    a, b = a[cross], b[cross]
    y = a[:, 1] + (x - a[:, 0]) / (b[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    if len(y) < 2:
        raise ValueError(f"Missing native posterior and anterior walls at x={x}")
    return y.min(), y.max()


def center_x(cut: np.ndarray) -> float:
    values = cut[:, :, 0]
    return float((values.min() + values.max()) / 2)


def displacement(mesh: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Keep the anterior wall fixed and weight the posterior footprint off-axis."""
    vertices, _ = mesh
    weights = np.zeros(len(vertices))
    for i in np.flatnonzero((vertices[:, 2] > PLAQUE_START_Z) & (vertices[:, 2] < PLAQUE_END_Z)):
        x, y, z = vertices[i]
        cut = section(mesh, z)
        middle = center_x(cut)
        scale = np.ptp(cut[:, :, 0]) / 2
        lateral = abs(x - middle) / (0.88 * scale)
        if lateral >= 1:
            continue
        lower, upper = chord(cut, x)
        t = (z - PEAK_Z) / ((PEAK_Z - PLAQUE_START_Z) if z < PEAK_Z else (PLAQUE_END_Z - PEAK_Z))
        support = (1 - t * t) ** 2 * (1 - lateral * lateral) ** 1.2
        # Keep vertex motion single-valued along the AP chord with an open anterior channel.
        available = (upper - lower) * 0.78
        weights[i] = min(support, available / 5) * np.clip((upper - y) / (upper - lower), 0, 1)
    return weights


def warp(vertices: np.ndarray, weights: np.ndarray, amplitude: float) -> np.ndarray:
    result = vertices.copy()
    result[:, 1] += amplitude * weights
    return result


def build(source: tuple[np.ndarray, np.ndarray]) -> dict[str, bytes]:
    vertices, faces = refine(source)
    weights = displacement((vertices, faces))
    weights[weights < 1e-5] = 0
    midline = center_x(section(source, PEAK_Z))

    def span(amplitude):
        candidate = warp(vertices, weights, amplitude)
        lo, hi = chord(section((candidate, faces), PEAK_Z), midline)
        return hi - lo - TARGET_RESIDUAL_MM

    amplitude = brentq(span, 0, 5)
    residual = warp(vertices, weights, amplitude)
    moving = weights > 0
    plaque_faces = faces[moving[faces].any(axis=1)]
    base = len(vertices)
    displacement_index = np.arange(base)
    displacement_index[moving] = base + np.arange(np.count_nonzero(moving))
    all_vertices = np.vstack((vertices, residual[moving]))
    shell = np.vstack((plaque_faces, displacement_index[plaque_faces[:, ::-1]]))
    keep, inverse = np.unique(shell, return_inverse=True)
    return {
        "residual-lumen": pack(residual, faces),
        "posterior-plaque": pack(all_vertices[keep], inverse.reshape(-1, 3)),
    }


def source_mesh(record: dict) -> tuple[np.ndarray, np.ndarray]:
    donors = {source["sourceId"]: source for source in record["sources"]}
    for key in (NATIVE, CORRECTED):
        pin = donors[key]
        raw = verify_bytes((REPO / pin["path"]).read_bytes(), pin)
    return decode(raw)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Fresh directory for replay")
    args = parser.parse_args()
    record = load_recipe_asset(RECORD)
    versions = record["revisions"][0]["exports"]
    outputs = build(source_mesh(record))
    for version in versions:
        verify_bytes(outputs[version["id"]], version)
    destination = args.output or OWNER / "exports/r01"
    destination.mkdir(parents=True, exist_ok=args.output is None)
    for version in versions:
        name = version["id"]
        install_verified_bytes(outputs[name], destination / f"{name}.mesh", version)
    print(f"Verified {len(outputs)} right ICA plaque exports in {destination}")


if __name__ == "__main__":
    main()
