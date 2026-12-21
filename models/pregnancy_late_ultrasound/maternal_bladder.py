"""An illustrative shallow bladder between the 32-week uterine and torso envelopes."""

import numpy as np
from scipy import ndimage
from skimage.measure import marching_cubes


def ease_max(a, b, width):
    return np.maximum(a, b) + 0.25 * np.maximum(width - np.abs(a - b), 0) ** 2 / width


def anterior_envelope(library, mesh, origin, step, shape):
    """Use the regional baker's directed ray crossings, retaining the anterior hit."""
    vertices, faces = mesh
    points = np.ascontiguousarray((vertices - origin) / step, "<f4")
    indices = np.ascontiguousarray(faces, "<u4")
    nx, ny, nz = shape
    crossings = np.zeros((nz, ny, nx), np.int16)
    near = np.full((nz, nx), np.inf, "<f4")
    far = -near.copy()
    library.crossings(
        points.ctypes.data,
        indices.ctypes.data,
        len(indices),
        nx,
        ny,
        nz,
        crossings.ctypes.data,
        near.ctypes.data,
        far.ctypes.data,
    )
    return far.T[:, None, :] * step + origin[1]


def build(inputs, library):
    origin = np.array([-44.0, 33.0, -113.0])
    step = 0.42
    shape = np.ceil(([44, 108, -54] - origin) / step).astype(int)
    x, y, z = np.ix_(*(v + step * np.arange(n) for v, n in zip(origin, shape, strict=True)))
    wall = anterior_envelope(library, inputs["uterus"], origin, step, shape)
    skin = anterior_envelope(library, inputs["torso"], origin, step, shape)
    if not np.isfinite(skin).all():
        raise ValueError("Maternal exterior does not span the bladder")
    wall = ndimage.maximum_filter(np.maximum(wall, 36), size=(4, 1, 6))
    wall = ndimage.gaussian_filter(wall, (2, 0, 2))
    plane = y - (62.8 + 0.50 * (z + 87) - 0.00165 * x * x)
    sac = (np.sqrt((x / 34.6) ** 2 + (plane / 13.8) ** 2 + ((z + 87) / 18.6) ** 2) - 1) * 13.8
    field = ease_max(ease_max(sac, wall + 1.65 - y, 5), y - skin + 3.35, 4)
    # Keep the densely sampled wall. Extract a single coarser display/slicing boundary.
    vertices, faces, *_ = marching_cubes(
        ndimage.gaussian_filter(field, 0.85),
        level=0,
        step_size=4,
        allow_degenerate=False,
        gradient_direction="descent",
    )
    return vertices.astype(float) * step + origin, faces


if __name__ == "__main__":
    from fidelity.gestation_pilot import verify_recipe

    verify_recipe("pregnancy-late")
