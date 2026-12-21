"""Sample the fitted thigh and thorax in their registered orthonormal frames."""

import numpy as np
from scipy import ndimage as nd

BOUNDS = {
    "mid-thigh": ([-10.6, -24.35, -28.15], [10.6, 35.65, 29.8]),
    "mid-chest": ([-27.3, -24.35, 1.15], [27.3, 26.4, 73.5]),
}


class Grid:
    def __init__(self, group, scene, meshes, pitch, raster, *, bounds=None):
        if bounds is None:
            low, high = BOUNDS[group]
            dims = np.ceil((np.asarray(high) - low) / pitch).astype(int) + 1
        else:
            # Explicit grid size keeps adjacent cell centers aligned across a shared edge.
            low, shape = bounds
            dims = np.asarray(shape, dtype=int)
        center, basis = scene["frame"]
        if group == "mid-thigh":
            # The thigh display frame puts the long axis first, the grid puts it last.
            basis = np.array(basis)[:, ::-1].copy()
        else:
            center = [-31.0, 35.0, 94.0]
            basis = np.asarray(basis)
        if not np.allclose(basis.T @ basis, np.eye(3)):
            raise ValueError(f"Invalid axes for {group}")
        self.basis = basis
        self.center = np.asarray(center)
        self.low = np.asarray(low)
        self.pitch = pitch
        self.dims = dims
        self.data = np.zeros(self.dims, "u1")
        self.meshes = meshes
        self.raster = raster
        self.meta = dict(
            dims=self.dims.tolist(),
            origin=low,
            spacing=[pitch] * 3,
            center=center,
            axes=basis.T.tolist(),
        )

    def local(self, name):
        points, faces = self.meshes[name]
        return (points.astype("f8") - self.center) @ self.basis, faces

    def sample(self, name, scale=1):
        points, faces = self.local(name)
        lo = np.maximum(0, np.floor((points.min(0) - self.low) / self.pitch).astype(int) - 1)
        hi = np.minimum(self.dims, np.ceil((points.max(0) - self.low) / self.pitch).astype(int) + 2)
        if not (lo < hi).all():
            raise ValueError(f"Outside detail grid: {name}")
        step = self.pitch / scale
        origin = self.low + lo * self.pitch - 0.5 * (self.pitch - step)
        samples = self.raster.mask(points, faces, origin, step, (hi - lo) * scale).T
        if scale > 1:
            nx, ny, nz = hi - lo
            samples = samples.reshape(nx, scale, ny, scale, nz, scale).mean((1, 3, 5)) >= 0.5
        mask = np.zeros(self.dims, bool)
        mask[tuple(slice(a, b) for a, b in zip(lo, hi, strict=True))] = samples
        return mask


def thigh(g, base):
    fetal = g.sample("bio-fetus")
    lab = g.data
    lab[fetal] = 44
    lab[
        fetal & ~nd.binary_erosion(fetal, iterations=max(1, round(0.45 / g.pitch)), border_value=1)
    ] = 45
    lab[~fetal & g.sample("amniotic-cavity")] = 46
    meta, labels = base
    transform = g.basis * g.pitch / np.asarray(meta["spacing"])[:, None]
    origin = (g.low @ g.basis.T + g.center - meta["origin"]) / meta["spacing"]
    original = nd.affine_transform(
        labels.T, transform, offset=origin, output_shape=tuple(g.dims), order=0
    )
    lab[~np.isin(original, [1, 11, 33, 19, 23, 9])] = 0
    shaft = g.sample("bio-normal-femur")
    proximal = g.sample("proximal-femoral-cartilage")
    distal = g.sample("distal-femoral-cartilage")
    close = nd.maximum_filter(shaft | proximal | distal, size=2 * round(1.95 / g.pitch) + 1)
    lab[(original == 9) & ~close] = 0
    lab[g.sample("thigh-muscle")] = 43
    lab[proximal] = 41
    lab[distal] = 42
    lab[shaft] = 40


def chest(g, scene):
    lab = g.data
    fetal = g.sample("bio-fetus")
    lab[fetal] = 60
    lab[g.sample("amniotic-cavity") & ~fetal & nd.maximum_filter(fetal, size=33)] = 62
    # Protect a 0.60 mm inferred inner boundary, allowing half a voxel of coverage.
    points, faces = g.local("bio-fetus")
    points = np.ascontiguousarray((points - g.low) / g.pitch, "f8")
    span = int(np.ceil((0.60 + g.pitch * 0.5) / g.pitch))
    surface = (
        fetal & ~nd.minimum_filter(fetal, size=2 * span + 1, mode="constant", cval=1)
    ).astype("u1")
    lab[g.raster.band(points, faces, 0.60 / g.pitch + 0.5, surface)] = 61

    def put(name):
        mask = g.sample(name)
        lab[mask] = scene["parts"][name]["material"]
        return mask

    for name in ["fetal-liver", "wall-kidneys", "thorax-diaphragm", "thorax-lungs"]:
        put(name)
    for name, wall in [("wall-stomach", 83), ("wall-umbilical-vein", 84)]:
        mask = g.sample(name)
        lab[nd.binary_dilation(mask, iterations=2) & fetal] = wall
        lab[mask & fetal] = scene["parts"][name]["material"]
    for name in [
        "spinal-centers",
        "left-fetal-ribs",
        "right-fetal-ribs",
        "thorax-trachea",
        "fetal-airway-lumen",
    ]:
        put(name)
    lab[g.sample("thorax-trachea", 4) & np.isin(lab, [60, 77, 78])] = 77
    wall = put("fetal-heart-wall")
    septum = put("ventricular-septum")
    blood = put("cardiac-blood-space")
    vessels = np.zeros_like(blood)
    for name in [
        "thorax-aortic-outflow",
        "thorax-pulmonary-outflow",
        "thorax-superior-vena-cava",
        "pulmonary-branches",
    ]:
        mask = g.sample(name)
        vessels |= mask
        lab[mask & blood] = scene["parts"][name]["material"]
    _, y, z = np.ix_(*[a + np.arange(n) * g.pitch for a, n in zip(g.low, g.dims, strict=True)])
    lab[wall & nd.binary_dilation(blood, iterations=4) & vessels & ((z > 51.2) | (y < -10.9))] = 85
    lab[wall & ~nd.binary_erosion(blood | wall | septum, iterations=2) & ~vessels] = 86
    for name in ["oval-foramen-flap", "mitral-plane", "tricuspid-plane"]:
        put(name)
