"""Compile lossless posture fields against the native HRA display exports (NumPy, SciPy)."""

import argparse
import gzip
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from assetkit.registry import AssetRegistry, ExportRef

ROOT = Path(__file__).resolve().parents[4]
SHELLS = ("breast_fat", "areola", "nipple", "mammary_lobes", "lactiferous_ducts")


def read_mesh(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Mesh identity mismatch: {path}")
    n, m = struct.unpack_from("<II", raw)
    if len(raw) != 8 + 12 * (n + m):
        raise ValueError(f"Invalid mesh: {path}")
    xyz = np.frombuffer(raw, "<f4", n * 3, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", m * 3, 8 + 12 * n)
    return xyz.astype(float), faces


def correspondence(native, target, sweep):
    """Find anchors in posed coordinates. Preserve independently reduced surfaces by residual."""
    posed = native.copy()
    x, y, z = native.T
    if sweep == "breast":
        fascia = -10.8 - 0.0011 * x**2 - 0.0006 * (z - 256) ** 2
        profile = np.exp(-(((x - 76) / 64) ** 6) - ((z - 290) / 76) ** 6)
        posed[:, 1] -= 0.38 * profile * np.maximum(y - fascia, 0)
    distance, anchors = cKDTree(posed).query(target)
    if sweep == "axilla":
        # Sample the authored shoulder rotation. The residual restores the exact
        # native contact patch, articulated arm and route-specific reduction.
        arm = np.flatnonzero((x > 78) & (z < 425))
        pivot = np.array([137, -55, 359])
        for weight in np.linspace(0.125, 1, 8):
            rotate = Rotation.from_rotvec(np.deg2rad([8, -36, 0]) * weight)
            samples = rotate.apply(native[arm] - pivot) + pivot
            candidate, ids = cKDTree(samples).query(target)
            better = candidate < distance
            anchors[better] = arm[ids[better]]
            distance[better] = candidate[better]
    return anchors, distance


def field(native, target, faces, sweep):
    anchors, distances = correspondence(native, target, sweep)
    # Binary64 differences exactly recover these binary32 coordinates. Re-indexing
    # also expresses the crop and each route's independently protected triangles.
    offsets = target - native[anchors]
    if not np.array_equal((native[anchors] + offsets).astype("<f4"), target):
        raise ValueError("Displacement failed exact coordinate replay")

    def differences(indices):
        return np.diff(indices.astype("<u4"), prepend=np.uint32(0)).astype("<u4").tobytes()

    header = struct.pack("<4sIII", b"EXT1", len(native), len(target), len(faces) // 3)
    data = header + differences(anchors) + offsets.T.astype("<f8").tobytes() + differences(faces)
    return gzip.compress(data, compresslevel=9, mtime=0), distances


def build(destination):
    catalog = json.loads(
        (ROOT / "experiments/ultrasound-sweep/gallery-discovery/catalog.json").read_text()
    )
    tours = {row["id"]: row for row in catalog["tours"]}
    registry = AssetRegistry.discover(ROOT)

    def mesh(sweep, slot):
        use = tours[sweep]["sceneAssets"][slot]
        ref = ExportRef(**{key: use[key] for key in ("asset", "revision", "export")})
        export = registry.require_export(ref)
        digest = tours[sweep]["meshSha256"][slot]
        if export.pin.sha256 != digest or export.local_path is None:
            raise ValueError(f"Missing or changed canonical input: {ref.key}")
        return read_mesh(export.local_path, digest)

    destination.mkdir(exist_ok=False, parents=True)
    bindings = {}
    for sweep, parts in (("breast", ("torso", *SHELLS)), ("axilla", ("torso",))):
        for slot in parts:
            base = tours["breast-subareolar"]["meshSha256"][slot]
            target = tours[sweep]["meshSha256"][slot]
            native, _ = mesh("breast-subareolar", slot)
            vertices, triangles = mesh(sweep, slot)
            raw, distances = field(native, vertices, triangles, sweep)
            digest = hashlib.sha256(raw).hexdigest()
            (destination / f"{digest}.raw").write_bytes(raw)
            bindings.setdefault(sweep, {})[slot] = dict(
                base=base,
                field=digest,
                result=target,
                bytes=len(raw),
                vertices=len(vertices),
                faces=len(triangles) // 3,
            )
            print(
                sweep,
                slot,
                len(raw),
                "bytes; posed anchor distance p50/p95/max mm",
                (np.quantile(distances, [0.5, 0.95, 1]) * 1.5).round(4),
            )
    focused = tours["breast-subareolar"]["meshSha256"]["torso"]
    bindings["breast-subareolar"] = {"torso": dict(base=focused, result=focused)}
    (destination / "bindings.json").write_text(json.dumps(bindings, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
