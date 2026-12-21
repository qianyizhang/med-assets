"""Two iliac wings and the paired arterial course around the existing bladder."""

import numpy as np
import trimesh
from fit_surface import boundary, closed, smooth, solid
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

UA = "wall-umbilical-arteries"
BL = "wall-fetal-bladder"
ILIAC = "iliac-wings"
MUSCLE = "thigh-muscle"
HEAD = "proximal-femoral-cartilage"
SP = "spinal-centers"


def wing(sign):
    # Long axis runs from sacroiliac margin to anterolateral crest, height in fetal z.
    nodes = np.array(
        [
            [5.25, -10.75, -14.7, 0.13, 0.8],
            [5.56, -10.47, -14.5, 0.65, 2.6],
            [6.95, -9.42, -14.1, 1.03, 4.25],
            [9.31, -7.61, -13.58, 1.00, 5.65],
            [11.63, -5.64, -12.87, 0.84, 6.0],
            [13.81, -3.16, -11.97, 0.68, 5.85],
            [15.36, -0.41, -10.82, 0.66, 5.45],
            [16.08, 2.83, -10.00, 0.67, 4.3],
            [16.4, 4.5, -9.57, 0.47, 2.75],
            [16.49, 5.1, -9.55, 0.08, 0.8],
        ]
    )
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(nodes[:, :3], axis=0), axis=1))]
    interp = PchipInterpolator(s, nodes)
    rows = []
    for h in np.linspace(0, s[-1], 57):
        x, y, z, t, w = interp(h)
        a = np.deg2rad(32 + 52 * smooth((h / s[-1] - 0.18) / 0.72))
        dx, dy = np.cos(a), np.sin(a)
        norm = np.hypot(dx, dy)
        theta = np.arange(32) * (2 * np.pi / 32)
        v = np.sin(theta)
        # The upper lip flares laterally. A thicker root tapers into the blade.
        u = t * np.cos(theta) * (1 - 0.18 * v) + 0.145 * w * v - 0.19 * t * v * v
        a = x + dy * u / norm
        b = y - dx * u / norm
        rows.append(
            np.stack(
                [sign * (a + 0.13 * sign * v), b + 0.15 * sign, z + w * v + 0.2 * sign], axis=1
            )
        )
    return closed(rows)


def arterial(v):
    x, y, z = v.T
    active = smooth((z + 20) / 6) * smooth((-1 - z) / 7)
    return (
        v
        + np.stack((np.sign(x) * 0.9 * smooth((y - 1) / 4), 0.05 * x, 0.0 * z), axis=1)
        * active[:, None]
    )


# revised terminals at the inferior margin of the cord
def terminals(p):
    x, y, z = p.T
    w = smooth((y - 17.9) / 4.1) * smooth((z - 4.6) / 4.4)
    return (
        p
        + np.stack(
            [
                np.sign(x) * 1.33 - 0.15 * (x - np.sign(x) * 1.43),
                0.20 - 0.15 * (y - 22.3),
                -0.88 - 0.15 * (z - 11.0),
            ],
            axis=1,
        )
        * w[:, None]
    )


def pelvic(m):
    m[ILIAC] = trimesh.util.concatenate([wing(-1), wing(1)])
    m[UA].vertices = arterial(m[UA].vertices)

    def buffer(n, d):
        c = m[n].copy()
        q = cKDTree(c.vertices)
        dist = q.sparse_distance_matrix(q, 1.05, output_type="coo_matrix")
        dist.data[:] = np.exp(-0.5 * (dist.data / 0.38) ** 2)
        # A smooth vector field keeps the skinny triangles from folding under offset.
        normals = dist @ c.vertex_normals
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        c.vertices = c.vertices + normals * d
        return solid(c)

    outer, *inside = sorted(m[MUSCLE].split(only_watertight=False), key=lambda a: -abs(a.volume))
    part = solid(outer)
    for n, s in ((UA, 0.12), (BL, 0.15), (ILIAC, 0.10)):
        part = part - buffer(n, s)
    m[MUSCLE] = trimesh.util.concatenate([boundary(part), *inside])
    # The terminal adjustment is beyond the thigh, anchored at the cord.
    m[UA].vertices = terminals(m[UA].vertices)
    return [ILIAC, UA, MUSCLE]
