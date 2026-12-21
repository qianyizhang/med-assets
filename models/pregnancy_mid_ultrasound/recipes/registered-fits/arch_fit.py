"""Smooth upper mediastinal channels with registered, open basal loops."""

import numpy as np
import trimesh
from fit_surface import boundary, smooth, solid
from scipy.interpolate import CubicSpline
from skimage.measure import marching_cubes

WALL = "fetal-heart-wall"
BLOOD = "cardiac-blood-space"
AO = "thorax-aortic-outflow"
PA = "thorax-pulmonary-outflow"
SVC = "thorax-superior-vena-cava"
TR = "thorax-trachea"
AIR = "fetal-airway-lumen"
LUNG = "thorax-lungs"
# x,y,z, lumen radius, wall thickness, mm. Starting diameters from measured parent sections.
PATHS = {
    AO: [
        [-2.66, 5.75, 58, 1.90, 0.41],
        [-2.28, 5.69, 60.30, 1.88, 0.41],
        [-1.74, 5.07, 62.37, 1.82, 0.43],
        [-1.27, 3.91, 64.06, 1.78, 0.43],
        [-1.34, 2.08, 64.94, 1.65, 0.42],
        [-1.95, -0.17, 65.04, 1.54, 0.44],
        [-2.75, -1.77, 64.61, 1.53, 0.42],
        [-3.39, -3.52, 64.25, 1.57, 0.43],
        [-3.86, -5.52, 63.02, 1.54, 0.42],
        [-4.28, -8.43, 61.95, 1.51, 0.41],
        [-4.53, -11.38, 60.25, 1.46, 0.40],
        [-4.18, -11.94, 58, 1.48, 0.39],
    ],
    PA: [
        [-4.33, 11.94, 58.10, 2.39, 0.45],
        [-6.65, 10.28, 60.30, 2.23, 0.43],
        [-8.14, 8.64, 62.12, 2.34, 0.43],
        [-8.42, 6.13, 63.06, 2.37, 0.43],
        [-8.02, 3.93, 63.96, 2.3, 0.45],
        [-6.94, 1.38, 64.19, 2.02, 0.45],
        [-5.62, -0.57, 64.22, 1.8, 0.45],
        [-3.67, -3.78, 64.21, 1.62, 0.42],
    ],
    SVC: [
        [3.68, 2.69, 58, 1.43, 0.4],
        [3.68, 2.94, 60.25, 1.41, 0.41],
        [3.49, 2.63, 62.2, 1.39, 0.4],
        [3.33, 1.46, 64.5, 1.38, 0.41],
        [3.45, 1.34, 66, 1.35, 0.40],
        [3.69, 1.96, 68.98, 1.24, 0.38],
    ],
}


def sweep(values, wall, lo, pitch, dims):
    """Sphere envelope with interpolated radii. Limit work to each sample's support."""
    nodes = np.array(values)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(nodes[:, :3], axis=0), axis=1))]
    samples = CubicSpline(s, nodes, bc_type="natural")(
        np.linspace(0, s[-1], round(s[-1] / 0.046) + 1)
    )
    phi = np.full(dims, 2, dtype=np.float32)
    for x, y, z, r, t in samples:
        radius = r + t * wall
        xyz = (np.array([x, y, z]) - lo) / pitch
        width = (radius + 1.15) / pitch
        ij = np.maximum(0, np.floor(xyz - width).astype(int))
        last = np.minimum(dims, np.ceil(xyz + width).astype(int) + 1)
        if (last <= ij).any():
            continue
        sl = tuple(slice(a, b) for a, b in zip(ij, last, strict=True))
        a, b, c = np.ix_(
            *[(np.arange(i, j) - center) ** 2 for i, j, center in zip(ij, last, xyz, strict=True)]
        )
        np.minimum(phi[sl], np.sqrt(a + b + c) * pitch - radius, out=phi[sl])
    return phi


def graft(names, wall=False, pitch=0.12):
    lo = np.array([-13.6, -15.2, 58.5])
    dims = np.ceil(([7.5, 15.5, 72.0] - lo) / pitch).astype(int)
    # Pad the retained side below the planned seam. The pad is removed before splicing.
    parts = [sweep(PATHS[name], wall, lo, pitch, dims) for name in names]
    phi = parts[0]
    for f in parts[1:]:
        phi = np.minimum(phi, f) - 0.18 * np.maximum(0, 1.0 - np.abs(phi - f) / 0.72) ** 2
    phi[:, :, 0] = 2
    v, f, _, _ = marching_cubes(phi, level=0, allow_degenerate=False, gradient_direction="descent")
    mesh = trimesh.Trimesh(v.astype(float) * pitch + lo, f, process=False)
    if mesh.volume < 0:
        mesh.invert()
    if not mesh.is_volume:
        raise ValueError("non-volume graft")
    return boundary(solid(mesh), 0.017)


def split(mesh, z, side):
    top = solid(mesh).trim_by_plane((0.0, 0.0, side), z * side)
    cut = boundary(top)
    mask = np.isclose(cut.vertices[:, 2], z, atol=1e-7, rtol=0)
    cut.update_faces(~mask[cut.faces].all(1))
    cut.remove_unreferenced_vertices()
    e = cut.edges[trimesh.grouping.group_rows(cut.edges_sorted, require_count=1)]
    links = dict(e)
    if len(links) != len(e):
        raise ValueError("Nonmanifold cut")
    loops = {}
    while links:
        first = next(iter(links))
        ids = [first]
        while (v := links.pop(ids[-1])) != first:
            ids.append(v)
        xy = cut.vertices[ids, :2]
        c = (xy.min(0) + xy.max(0)) * 0.5
        key = "desc" if c[1] < 0 else SVC if c[0] > 1 else PA if c[0] < -4.4 else AO
        if key in loops:
            raise ValueError("Bad cut " + key)
        loops[key] = np.array(ids)
    return cut, loops


def stitch(v, base, tip):
    # Walk the opposing rims once and connect monotonically by polar angle.
    def radial(idx):
        xy = v[idx, :2]
        c = (xy.max(0) + xy.min(0)) / 2
        uv = xy - c
        angles = np.unwrap(np.arctan2(uv[:, 1], uv[:, 0]))
        sign = np.sign(angles[-1] - angles[0])
        k = np.argmin(abs(np.arctan2(uv[:, 1], uv[:, 0])))
        idx = np.roll(idx, -k)
        angles = np.unwrap(np.roll(angles * sign, -k))
        angles -= round(angles[0] / (2 * np.pi)) * 2 * np.pi
        return np.append(idx, idx[0]), np.append(angles, angles[0] + 2 * np.pi), sign

    b, s, d = radial(base)
    h, t, r = radial(tip[::-1])
    if r != d:
        raise ValueError("Mismatched winding")
    faces = []
    j = k = 0
    while j < len(base) or k < len(tip):
        if k == len(tip) or (j < len(base) and s[j + 1] < t[k + 1]):
            faces.append([b[j + 1], b[j], h[k]])
            j += 1
        else:
            faces.append([b[j], h[k], h[k + 1]])
            k += 1
    return faces


def join(orig, tip):
    a, at = split(orig, 60.05, -1)
    b, bt = split(tip, 60.97, 1)
    if at.keys() != bt.keys():
        raise ValueError(f"Missing port {at.keys()} {bt.keys()}")
    off = len(a.vertices)
    v = np.vstack([a.vertices, b.vertices])
    faces = [a.faces, b.faces + off]
    for k, loop in at.items():
        faces.append(np.asarray(stitch(v, loop, bt[k] + off)))
    final = trimesh.Trimesh(v, np.vstack(faces), process=False)
    if not final.is_volume or orig.euler_number != final.euler_number:
        raise ValueError("Port lost topology")
    return final


def airway(v):
    x, y, z = v.T
    # Source path from gestational_anatomy.VESSELS. All distances in fetal mm.
    x0 = np.interp(z, [55.8, 63, 76], [-0.15, 0, 0])
    y0 = np.interp(z, [55.8, 63, 76], [-9.1, -8.8, -8.4])
    dx, dy = x - x0, y - y0
    r = np.hypot(dx, dy)
    w = smooth((z - 54.5) / 6.5) * smooth((78 - z) / 9)
    outer = smooth((r - 0.97) / 0.42)
    size = 1.0 + w * (0.213 + 0.139 * outer)
    amount = smooth((z - 56.0) / 7.2)
    retreat = smooth((z - 67.0) / 10.25)
    xs = 0.35 + 1.04 * amount - 0.9 * retreat
    ys = 4.36 + 1.35 * amount - 1.85 * retreat
    return np.stack(
        [
            x0 + xs + dx * size,
            y0 + ys + dy * (size - w * (0.017 + 0.12 * smooth((-dy - 0.56) / 0.86))),
            z,
        ],
        axis=1,
    )


def arches(m):
    outer, inner, sept = sorted(m[WALL].split(only_watertight=False), key=lambda p: -abs(p.volume))
    if not np.isclose(inner.volume, -m[BLOOD].volume, rtol=1e-8):
        raise ValueError("Unexpected inner wall")
    branches = [AO, PA, SVC]
    a = join(outer, graft(branches, True))
    b = join(m[BLOOD], graft(branches))
    rev = b.copy()
    rev.invert()
    m[WALL] = trimesh.util.concatenate((a, rev, sept))
    m[BLOOD] = b
    for name in branches:
        m[name] = join(m[name], graft([name], True))
    for name in (TR, AIR):
        m[name].vertices = airway(m[name].vertices)
    return [WALL, BLOOD, AO, PA, SVC, TR, AIR]
