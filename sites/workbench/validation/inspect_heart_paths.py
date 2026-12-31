"""Report source overlap and local blood-label paths in the selected adult echo study.

A path between two named regions in a sampled volume is evidence about the material
field. It does not establish valve function, blood flow or grayscale recognition.
"""

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy import ndimage

from assetkit.occupancy import Grid, Occupancy
from assetkit.solids import measure
from sites.workbench.regional_player import selected_study

from .occupancy_fields import registered_labels
from .raster import Raster
from .relationship_measurements import part


def xyz[T](values: Sequence[T]) -> tuple[T, T, T]:
    x, y, z = values
    return x, y, z


@dataclass(frozen=True)
class Passage:
    seeds_zyx: tuple[tuple[int, ...], tuple[int, ...]]
    faces: bool
    including_diagonals: bool


def passage(
    a: Occupancy, b: Occupancy, membership_count: np.ndarray, blood: np.ndarray
) -> Passage | None:
    """Restrict both seeds and path to the pair. A missing unique seed is indeterminate."""
    shape = a.grid.dims[::-1]
    if a.grid != b.grid or membership_count.shape != shape or blood.shape != shape:
        raise ValueError("Expected masks and material on a common grid")
    if blood.dtype != np.bool_ or a.name == b.name:
        raise ValueError("Expected a boolean material mask and two different roles")
    # Retain a one-cell zero border for the distance transform, including at the grid edge.
    lo = np.minimum(a.start, b.start)[::-1]
    hi = np.maximum(np.array(a.start[::-1]) + a.mask.shape, np.array(b.start[::-1]) + b.mask.shape)
    crop = tuple(slice(i, j) for i, j in zip(lo, hi, strict=True))

    def mask(role: Occupancy):
        local = np.zeros(hi - lo, dtype=bool)
        start = np.array(role.start[::-1]) - lo
        local[tuple(slice(i, i + n) for i, n in zip(start, role.mask.shape, strict=True))] = (
            role.mask
        )
        return local

    x, y = mask(a), mask(b)
    allowed = blood[crop] & (x | y) & (membership_count[crop] == x.astype(int) + y)

    def seed(exclusive):
        # Deepest unique painted cell in index space. Break ties in ZYX array order.
        depth = ndimage.distance_transform_edt(np.pad(exclusive, 1))[1:-1, 1:-1, 1:-1]
        return np.unravel_index(depth.argmax(), depth.shape)

    first, second = allowed & x & ~y, allowed & y & ~x
    if not first.any() or not second.any():
        return None
    p, q = seed(first), seed(second)

    def connected(order):
        groups, _ = ndimage.label(allowed, ndimage.generate_binary_structure(3, order))
        return bool(groups[p] == groups[q])

    seeds = tuple(map(int, lo + p)), tuple(map(int, lo + q))
    return Passage(seeds, connected(1), connected(3))


def inspect(study_path: Path) -> dict:
    study = selected_study(study_path)
    region = study.regions["echo-thorax"]
    grid = Grid(region["id"], xyz(region["dims"]), xyz(region["spacing"]), xyz(region["origin"]))
    raster = Raster()
    cases = {}
    for state in [region, *region["variants"]]:
        if state.get("details") or region.get("patches"):
            raise ValueError("This baseline reader requires unpatched native cardiac fields")
        meta, labels = registered_labels(study, state["volumeStem"])
        if any(meta[k] != region[k] for k in ("dims", "origin", "spacing")):
            raise ValueError("Material and surface registration differ")
        [code] = [row["id"] for row in meta["tissues"] if row["name"] == "Vessel lumen"]
        blood = labels == code
        roles = {}
        counts = np.zeros(blood.shape, dtype=np.uint16)
        for mesh in state["displayMeshes"]:
            name = mesh["role"]
            if not name.endswith("-lumen"):
                continue
            if name in roles:
                raise ValueError(f"Ambiguous lumen {name}")
            role = part(study, grid, raster, mesh["path"], name)
            roles[name] = role
            counts[role.support.slices] += role.support.mask
        pairs = {}
        for (first, a), (second, b) in combinations(roles.items(), 2):
            common = a.support.shared(b.support)
            path = passage(a.support, b.support, counts, blood)
            pairs[f"{first}/{second}"] = dict(
                intersection_mm3=round(measure(a.solid.intersection(b.solid)).mm3, 6),
                shared_cells=int(common.mask.sum()),
                shared_blood_cells=int(np.count_nonzero(blood[common.slices] & common.mask)),
                passage=asdict(path) if path else None,
            )
        key = "base" if state is region else state["id"]
        cases[key] = dict(volume=meta["sha256"], blood_code=code, pairs=pairs)
    return dict(study=study.digest, region=region["id"], cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    print(json.dumps(inspect(parser.parse_args().study), indent=2, sort_keys=True, allow_nan=False))
