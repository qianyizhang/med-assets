"""Sample closed surfaces on the regional grid. Mesh and grid coordinates use millimetres."""

import ctypes as ct
import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent


def dimensions(shape):
    if (
        len(shape) != 3
        or any(not isinstance(n, (int, np.integer)) or n <= 0 for n in shape)
        or math.prod(map(int, shape)) > 2**31 - 1
    ):
        raise ValueError("Invalid raster dimensions")
    return tuple(map(int, shape))


def triangles(points, faces, dtype):
    xyz = np.ascontiguousarray(points, dtype)
    indices = np.asarray(faces)
    if (
        xyz.ndim != 2
        or xyz.shape[1] != 3
        or not np.isfinite(xyz).all()
        or not xyz.size
        or np.abs(xyz).max() >= 2**30
        or indices.ndim != 2
        or indices.shape[1] != 3
        or not indices.size
        or indices.dtype.kind not in "iu"
        or indices.size > 2**31 - 1
        or indices.min() < 0
        or indices.max() >= len(xyz)
    ):
        raise ValueError("Invalid raster triangles")
    return xyz, np.ascontiguousarray(indices, np.uint32)


class Raster:
    """Compile once per bake. Keep array storage owned by Python throughout each native call."""

    def __init__(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "raster.so"
            subprocess.run(
                [
                    "cc",
                    "-std=c11",
                    "-O3",
                    "-shared",
                    "-fPIC",
                    HERE / "crossings.c",
                    HERE / "skin_band.c",
                    "-o",
                    target,
                    "-lm",
                ],
                check=True,
            )
            lib = ct.CDLL(str(target))
        ptr = ct.c_void_p
        mesh = [ptr, ptr, ct.c_int, ct.c_int, ct.c_int, ct.c_int]
        self.crossings = lib.crossings
        self.crossings.argtypes = [*mesh, ptr, ptr, ptr]
        self.crossings.restype = None
        self._band = lib.band
        self._band.argtypes = [*mesh, ct.c_double, ptr]
        self._band.restype = None

    def mask(self, points, faces, origin, spacing, dims, *, surface=False):
        """Return depth crossings in z,y,x storage order, with an optional exterior skin."""
        nx, ny, nz = dimensions(dims)
        step = np.broadcast_to(spacing, (3,))
        if not np.all(np.isfinite(step) & (step > 0)):
            raise ValueError("Invalid raster spacing")
        xyz, indices = triangles((np.asarray(points) - origin) / spacing, faces, np.float32)
        hits = np.zeros((nz, ny, nx), "i2")
        front = np.full((nz, nx), np.inf, "f4")
        back = -front.copy()
        self.crossings(
            xyz.ctypes.data,
            indices.ctypes.data,
            len(indices),
            nx,
            ny,
            nz,
            hits.ctypes.data,
            front.ctypes.data,
            back.ctypes.data,
        )
        if not surface:
            return hits.cumsum(1, dtype="i2") != 0
        y = np.arange(ny)[None, :, None]
        inside = (y >= front[:, None, :]) & (y <= back[:, None, :])
        near = np.minimum(abs(y - front[:, None, :]), abs(back[:, None, :] - y))
        return inside, inside & (near * step[1] <= max(1.35, step[1]))

    def band(self, points, faces, radius, candidates):
        """Test triangle distance in voxel units on the fine grid's x,y,z candidate cells."""
        xyz, indices = triangles(points, faces, np.float64)
        dims = dimensions(candidates.shape)
        if not 0 < radius < 2**30:
            raise ValueError("Invalid band radius")
        cells = np.asarray(candidates, dtype=bool).astype(np.uint8, order="C")
        self._band(
            xyz.ctypes.data, indices.ctypes.data, len(indices), *dims, radius, cells.ctypes.data
        )
        return cells == 2
