"""Validate authored sweep poses, mesh payloads and sampled images."""

import json
import math
import struct
from array import array
from pathlib import Path
from sys import byteorder

from ..artifacts import unique_keys

KEYFRAMES = (12, 48)
FRAME_COUNT = KEYFRAMES[-1] + 1
RASTER_SIZE = (500, 350)


def read_poses(path: Path):
    declaration = path.read_text(encoding="utf-8").strip()
    prefix = "const sweep = "
    if not declaration.startswith(prefix) or not declaration.endswith(";"):
        raise ValueError(f"Invalid sweep declaration: {path}")
    frames = json.loads(declaration[len(prefix) : -1], object_pairs_hook=unique_keys)
    if not isinstance(frames, list) or len(frames) != FRAME_COUNT:
        raise ValueError(f"Expected {FRAME_COUNT} poses: {path}")
    for index, frame in enumerate(frames):
        try:
            points = [tuple(map(float, frame[name])) for name in ("contact", "width", "beam")]
            angle = frame["degrees"]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid pose {index}: {path}") from exc
        if not (
            all(len(row) == 3 and all(map(math.isfinite, row)) for row in points)
            and isinstance(angle, (int, float))
            and math.isfinite(angle)
        ):
            raise ValueError(f"Invalid pose {index}: {path}")
        _, width, beam = points
        if (
            abs(math.fsum(v * v for v in width) - 1) > 2e-5
            or abs(math.fsum(v * v for v in beam) - 1) > 2e-5
            or abs(math.fsum(w * b for w, b in zip(width, beam, strict=True))) > 1e-5
        ):
            raise ValueError(f"Invalid pose {index}: {path}")
    return frames


def validate_mesh(raw: bytes, path) -> None:
    """Check the packed little-endian vertex and triangle streams."""
    if len(raw) >= 8:
        vertices, faces = struct.unpack_from("<2I", raw)
        if vertices and faces and len(raw) == 8 + 12 * (vertices + faces):
            positions, indices = array("f"), array("I")
            data = memoryview(raw)
            end = 8 + 12 * vertices
            positions.frombytes(data[8:end])
            indices.frombytes(data[end:])
            if byteorder != "little":
                positions.byteswap()
                indices.byteswap()
            if all(map(math.isfinite, positions)) and max(indices) < vertices:
                return
    raise ValueError(f"Invalid packed mesh: {path}")


def validate_image(path: Path, sweep_frame=False) -> None:
    from PIL import Image

    try:
        with Image.open(path) as image:
            if image.format != "WEBP" or (sweep_frame and image.size != RASTER_SIZE):
                raise ValueError(f"Unexpected WebP format or dimensions: {path}")
            image.load()
    except OSError as exc:
        raise ValueError(f"Cannot decode WebP: {path}") from exc
