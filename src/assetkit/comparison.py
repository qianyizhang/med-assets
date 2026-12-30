"""Local geometry evidence. Screening uses small projections, verification uses triangle corners."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from med_assets.glb import decode_single_buffer

from .blobs import read_verified
from .components import NamedSurfaces, candidates, identifiers, packed_parts, topology

# Review screen only. A near match cannot enable a visibility preset.
NEAR_LIMIT = 0.002

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    HAS_NUMPY = False
else:
    HAS_NUMPY = True

type Row = dict[str, Any]
type Surface = dict[str, np.ndarray]


def _matrix(node: Row) -> np.ndarray:
    if "matrix" in node:
        return np.asarray(node["matrix"], dtype=float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    out = np.eye(4)
    out[:3, :3] = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ) * node.get("scale", [1, 1, 1])
    out[:3, 3] = node.get("translation", [0, 0, 0])
    return out


def _glb(data: bytes, _row: Row) -> Surface:
    doc, raw = decode_single_buffer(data)

    def values(i: int, kind: str) -> np.ndarray:
        a = doc["accessors"][i]
        if a["type"] != kind or "sparse" in a or a.get("normalized"):
            raise ValueError("Unsupported accessor")
        v = doc["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        width = 3 if kind == "VEC3" else 1
        if (dtype.kind == "f") != (width == 3):
            raise ValueError("Wrong attribute type")
        size = width * dtype.itemsize
        stride = v.get("byteStride", size)
        start = v.get("byteOffset", 0)
        offset = start + a.get("byteOffset", 0)
        end = offset + (a["count"] - 1) * stride + size
        if stride < size or not 0 <= start <= offset < end <= start + v["byteLength"] <= len(raw):
            raise ValueError("Invalid attribute bounds")
        return np.ndarray((a["count"], width), dtype, raw, offset, (stride, dtype.itemsize))

    result = NamedSurfaces()
    visited = set()

    def visit(i: int, parent: np.ndarray) -> None:
        if i in visited:
            raise ValueError("Repeated scene node")
        visited.add(i)
        n = doc["nodes"][i]
        transform = parent @ _matrix(n)
        if "mesh" in n:
            mesh = doc["meshes"][n["mesh"]]
            if "skin" in n:
                raise ValueError("Non-base pose")
            name = n.get("name") or f"Node {i}"
            if name in result:
                name = f"{name} #{i}"
            result.identify(name, n.get("extras"))
            triangles = []
            for p in mesh["primitives"]:
                if p.get("mode", 4) != 4:
                    raise ValueError("Non-triangular primitive")
                points = values(p["attributes"]["POSITION"], "VEC3")
                weights = n.get("weights", mesh.get("weights", []))
                if weights:
                    for weight, target in zip(weights, p.get("targets", []), strict=True):
                        if weight and "POSITION" in target:
                            points = points + weight * values(target["POSITION"], "VEC3")
                world = points @ transform[:3, :3].T + transform[:3, 3]
                if "indices" in p:
                    world = world[values(p["indices"], "SCALAR").ravel()]
                triangles.append(world.reshape(-1, 3, 3))
            result[name] = np.concatenate(triangles)
        for child in n.get("children", []):
            visit(child, transform)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(root, np.eye(4))
    return result


def _packed(data: bytes, row: Row) -> Surface:
    v, n = map(int, np.frombuffer(data, "<u4", 2))
    if not v or not n or len(data) != 8 + (v + n) * 12:
        raise ValueError("Invalid mesh counts")
    p = np.frombuffer(data, "<f4", 3 * v, 8).reshape(-1, 3).astype(float)
    if row.get("affine"):
        m = np.array(row["affine"])
        p = p @ m[:3, :3].T + m[:3, 3]
    if row.get("affine") or (row.get("frame") or {}).get("convention") == "authored-sweep":
        p = p[:, [0, 2, 1]] * [1, 1, -1]
    faces = np.frombuffer(data, "<u4", 3 * n, 8 + 12 * v).reshape(-1, 3)
    if row.get("shells"):
        return packed_parts(p, faces, row["shells"])
    return {"Surface": p[faces]}


READERS: dict[str, Callable[[bytes, Row], Surface]] = {"glb": _glb, "mesh": _packed}


def surface(repo: Path, row: Row) -> Surface:
    if row["storage"] != "verified" or row["format"] not in READERS:
        raise ValueError("No supported local surface")
    if not HAS_NUMPY:
        raise ValueError("Geometry checks require NumPy from the development environment")
    raw = read_verified(repo, row.get("checkoutPath", row["path"]), row["sha256"], row["bytes"])
    try:
        result = READERS[row["format"]](raw, row)
        if not result or any(not a.size or not np.isfinite(a).all() for a in result.values()):
            raise ValueError("Empty or invalid surface")
        return result
    except (IndexError, KeyError, TypeError, OverflowError, RecursionError, ValueError) as exc:
        raise ValueError("Unsupported geometry or pose") from exc


@dataclass(frozen=True)
class Sketch:
    faces: int
    names: frozenset[str]
    signature: tuple[int, ...]
    projections: int
    components: frozenset[str]
    sample: np.ndarray | None


def sketch(parts: Surface) -> Sketch:
    # Screen in the three orthogonal planes. The bits measure sampled vertex
    # coverage, not volumetric overlap or a judgment of anatomical similarity.
    samples = np.concatenate([a.reshape(-1, 3)[:: max(1, a.size // 90000)] for a in parts.values()])
    lo = np.min(samples, axis=0)
    extent = np.ptp(samples, axis=0)
    span = float(max(extent))
    if span <= 0:
        raise ValueError("Zero extent")
    q = np.clip(np.rint((samples - lo - extent / 2) * 23 / span + 11.5), 0, 23).astype(int)
    pixels = np.zeros((3, 24, 24), dtype=bool)
    for i in range(3):
        pixels[i, q[:, i], q[:, (i + 1) % 3]] = True
    # Separate from the view screen. This fingerprint survives UV splits and
    # face reordering. Always confirm against full surfaces before reuse.
    moments = (samples - samples.mean(axis=0)) / span
    sig = tuple(int(x) for x in np.rint(np.r_[extent / span, moments.std(axis=0)] * 1000))
    return Sketch(
        sum(map(len, parts.values())),
        frozenset(parts) - {"Surface"},
        sig,
        int.from_bytes(np.packbits(pixels).tobytes()),
        frozenset(identifiers(parts)),
        _sample(next(iter(parts.values()))) if len(parts) == 1 else None,
    )


def _sample(faces):
    points = faces.reshape(-1, 3)
    low, high = points.min(axis=0), points.max(axis=0)
    steps = np.linspace(0, len(points) - 1, 32, dtype=int)
    return (points[steps] - (high + low) / 2) / np.max(high - low)


def near_candidate(a: Sketch, b: Sketch) -> bool:
    return (
        a.faces == b.faces
        and a.sample is not None
        and b.sample is not None
        and bool(np.max(np.abs(a.sample - b.sample)) <= NEAR_LIMIT)
    )


def projection_match(a: Sketch, b: Sketch) -> float:
    return (a.projections & b.projections).bit_count() / max(
        1, (a.projections | b.projections).bit_count()
    )


def bounds(parts: Surface, names: list[str]) -> tuple[np.ndarray, float]:
    lows, highs = [], []
    for k in names:
        points = parts[k].reshape(-1, 3)
        lows.append(points.min(axis=0))
        highs.append(points.max(axis=0))
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    return (low + high) / 2, float(np.max(high - low))


def compare(a: Surface, b: Surface) -> Row:
    """Map B onto A by positive uniform scale and translation only."""
    pairs = candidates(a, b)
    anchors = [(x, y) for x, y in pairs if len(a[x]) == len(b[y])]
    ca, sa = bounds(a, [x for x, _ in anchors] or list(a))
    cb, sb = bounds(b, [y for _, y in anchors] or list(b))
    if min(sa, sb) <= 0:
        raise ValueError("Degenerate surface")
    scale = sa / sb
    offset = ca - cb * scale
    tolerance = sa * 0.000001
    matched = []
    maximum = 0.0
    differences: list[Row] = []
    near_error = None
    for x, y in pairs:
        left, right = a[x], b[y] * scale + offset
        if len(left) != len(right):
            differences.append(
                dict(a=x, b=y, kind="Different topology", triangles=[len(left), len(right)])
            )
            continue
        delta = left - right
        error = float(np.sqrt(np.max(np.einsum("ijk,ijk->ij", delta, delta))))
        if error > tolerance:
            if len(a) == len(b) == 1 and error / sa < NEAR_LIMIT:
                near_error = error / sa
            change = topology(left, right, tolerance)
            differences.append(dict(a=x, b=y, **change))
            if change["kind"] != "Reordered faces":
                continue
            error = change["maxError"]
        matched.append((x, y))
        maximum = max(maximum, error)
    # Give the reviewer a common tight frame for a disputed named component.
    # Whole-body framing can reduce a molar to a few pixels.
    if len(a) > 1 or len(b) > 1:
        for item in differences:
            left = a[item["a"]].reshape(-1, 3)
            right = b[item["b"]].reshape(-1, 3) * scale + offset
            low = np.minimum(left.min(0), right.min(0))
            high = np.maximum(left.max(0), right.max(0))
            if (span := float(np.max(high - low))) > 0:
                item["viewCenter"] = ((low + high) / 2).tolist()
                item["viewSpan"] = span
    only_a = sorted(a.keys() - {x for x, _ in matched})
    only_b = sorted(b.keys() - {y for _, y in matched})
    common = sum(len(a[x]) for x, _ in matched)
    result = "different"
    if common:
        result = (
            "same"
            if not only_a and not only_b
            else "subset"
            if not only_a or not only_b
            else "partial"
        )
    # Include context outside the fitted subset in linked views. In particular,
    # an isolated rib may occupy only a small part of the full skeleton.
    ac, aw = bounds(a, list(a))
    bc, bw = bounds(b, list(b))
    bc = bc * scale + offset
    bw *= scale
    least = np.minimum(ac - aw / 2, bc - bw / 2)
    greatest = np.maximum(ac + aw / 2, bc + bw / 2)
    return dict(
        viewCenter=((least + greatest) / 2).tolist(),
        viewSpan=float(np.max(greatest - least)),
        result=result,
        relationship=(
            "Near-duplicate geometry"
            if not matched and near_error is not None
            else {
                "same": "Equivalent geometry",
                "subset": "Geometric subset",
                "partial": "Partial overlap",
                "different": "Unconfirmed",
            }[result]
        ),
        nearError=near_error,
        differences=differences,
        shared=matched,
        faceGroups=[getattr(parts, "face_indices", {}) for parts in (a, b)],
        onlyA=only_a,
        onlyB=only_b,
        faces=common,
        totalA=sum(map(len, a.values())),
        totalB=sum(map(len, b.values())),
        maxError=maximum if common else None,
        tolerance=tolerance,
        scale=scale,
        offset=offset.tolist(),
        center=ca.tolist(),
        span=sa,
    )
