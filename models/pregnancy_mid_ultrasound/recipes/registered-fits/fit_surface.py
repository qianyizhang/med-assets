"""Physical coordinates for the registered 20-week subject and surface operations."""

from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from bake_regional_volumes import packed, unpack

ROOT = Path(__file__).resolve().parents[4]
OWNER = ROOT / "models/pregnancy_mid_ultrasound"
CENTER = np.array([-31.0, 35.0, 94.0])
# Columns of the fetal-to-maternal rotation from the registered trunk.
AXES = np.array(
    [
        [0.29237170472273666, 0.0, 0.9563047559630354],
        [0.0, 0.9999999999999999, 0.0],
        [-0.9563047559630354, 0.0, 0.29237170472273666],
    ]
)


def local(raw, scale=1.0):
    v, f = unpack(raw, "registered master")
    return trimesh.Trimesh((v * scale - CENTER) @ AXES, f, process=False)


def export(mesh):
    return packed(mesh.vertices @ AXES.T + CENTER, mesh.faces)


def solid(mesh):
    out = mf.Manifold(
        mf.Mesh64(
            np.array(mesh.vertices, float, order="C", copy=True),
            np.ascontiguousarray(mesh.faces, np.uint64),
        )
    )
    if out.status() != mf.Error.NoError:
        raise ValueError(out.status())
    return out


def boundary(man, tol=0):
    if tol:
        man = man.simplify(tol)
    if man.status() != mf.Error.NoError or man.is_empty():
        raise ValueError("Invalid solid boundary")
    r = man.to_mesh64()
    return trimesh.Trimesh(r.vert_properties[:, :3], r.tri_verts, process=False)


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def closed(rows):
    """Join parametric rings. Use the exact same points on the seam."""
    rows = np.array(rows)
    n, m, _ = rows.shape
    pts = np.vstack([rows.reshape(-1, 3), rows[0].mean(0), rows[-1].mean(0)])
    a = np.arange(m * (n - 1))
    b = np.roll(a.reshape(-1, m), -1, axis=1).reshape(-1)
    faces = np.vstack(
        [
            np.stack([a, b, a + m], axis=1),
            np.stack([b, b + m, a + m], axis=1),
            np.stack([b[:m], a[:m], np.full(m, m * n)], axis=1),
            np.stack([a[-m:] + m, b[-m:] + m, np.full(m, m * n + 1)], axis=1),
        ]
    )
    s = trimesh.Trimesh(pts, faces, process=False)
    if s.volume < 0:
        s.invert()
    if not s.is_volume:
        raise ValueError("Open loft")
    return s
