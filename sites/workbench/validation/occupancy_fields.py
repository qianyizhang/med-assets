"""Read registered source occupancy, label fields and the saved beam samples."""

import base64
import hashlib
import json
import math
import subprocess
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from assetkit.occupancy import Grid, Occupancy
from med_assets.artifacts import unique_keys
from sites.workbench.volumetric import RegionalBundle

RAYS = Path(__file__).with_name("occupancy-rays.mjs")


def catalog(study: RegionalBundle) -> dict:
    return json.loads(
        subprocess.run(
            ["node", str(RAYS), "--catalog"],
            input=json.dumps(study.manifest).encode(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
    )


def registered_labels(study: RegionalBundle, stem: str):
    meta = json.loads(study.read(stem + ".json"), object_pairs_hook=unique_keys)
    raw = study.read(stem + ".bin")
    if len(raw) != math.prod(meta["dims"]) * 4 or hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise ValueError(f"Invalid material volume {stem}")
    return meta, np.frombuffer(raw, "u1").reshape(*reversed(meta["dims"]), 4)[..., 3]


def decode_detail(detail, raw: bytes):
    n = math.prod(detail["dims"])
    indexed = detail["encoding"] == "labels-deflate"
    length = n + 1024 if indexed else 4 * n
    decoder = zlib.decompressobj()
    packed = decoder.decompress(raw, length + 1)
    if len(packed) != length or not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid detail payload")
    data = np.frombuffer(packed, np.uint8)
    if indexed:
        data = data[:1024].reshape(256, 4)[data[1024:]]
    if hashlib.sha256(data).hexdigest() != detail["sha256"]:
        raise ValueError("Detail digest mismatch")
    return data.reshape(*reversed(detail["dims"]), 4)[..., 3]


def overlay(grid: Grid, labels, meta, values, *, detail: bool) -> int:
    """Sample a registered detail or patch at native cell centers, last nonzero wins."""
    # Only oriented detail grids subtract their frame center in detailShader.
    # Regional patches have absolute origins even when metadata names a lesion center.
    center = np.asarray(meta["center"]) if detail else np.zeros(3)
    axes = np.asarray(meta["axes"]) if detail else np.eye(3)
    origin = np.asarray(meta["origin"])
    spacing = np.asarray(meta["spacing"])
    dims = np.asarray(meta["dims"])
    if tuple(dims[::-1]) != values.shape or not np.all(np.isfinite(spacing) & (spacing > 0)):
        raise ValueError("Invalid overlay grid")
    extrema = origin + (np.indices((2, 2, 2)).reshape(3, -1).T * dims - 0.5) * spacing
    corners = (center + extrema @ axes - grid.origin) / grid.spacing
    lo = np.maximum(np.floor(corners.min(axis=0)).astype(int), 0)
    hi = np.minimum(np.ceil(corners.max(axis=0)).astype(int) + 1, grid.dims)
    if np.any(hi <= lo):
        return 0
    cells = np.indices(tuple(hi - lo)).reshape(3, -1).T + lo
    local = (cells * grid.spacing + grid.origin - center) @ axes.T
    xyz = np.floor((local - origin) / spacing + 0.5).astype(int)
    valid = np.all((xyz >= 0) & (xyz < dims), axis=1)
    layer = values[tuple(xyz[valid, ::-1].T)]
    active = layer > 0
    labels[tuple(cells[valid][active, ::-1].T)] = layer[active]
    return int(active.sum())


def materials(study: RegionalBundle, grid: Grid, region, state, patch, filling):
    meta, native = registered_labels(study, state["volumeStem"])
    if any(meta[key] != region[key] for key in ("origin", "spacing", "dims")):
        raise ValueError("Native material and display grids differ")
    labels = native.copy()
    overrides = {}
    if not region.get("gland") and meta.get("glandRemap"):
        labels[labels == 7] = 2
    for detail in state.get("details", []):
        if filling and detail["id"] == filling[0]["chest"]["id"]:
            detail = filling[0]["chest"]
            data = filling[1]["filling/" + detail["path"]]
        else:
            data = study.read(detail["path"])
        overrides[detail["id"]] = overlay(
            grid, labels, detail, decode_detail(detail, data), detail=True
        )
    if patch:
        selection = next(p for p in region["patches"] if p["id"] == patch)
        if "axes" in selection:
            raise ValueError("A transformed lesion requires its own registration")
        spec, arr = registered_labels(study, selection["stem"])
        overrides[patch] = overlay(grid, labels, spec, arr, detail=False)
    return labels, overrides


def memberships(grid: Grid, parts: list[Occupancy], labels):
    """Assign a compact key to *all* roles at each center, before paint priority."""
    tags = np.zeros(grid.dims[::-1], dtype="<u2")
    members: list[tuple[str, ...]] = [()]
    for part in parts:
        block = tags[part.slices]
        present = block[part.mask]
        previous, inverse = np.unique(present, return_inverse=True)
        if len(members) + len(previous) > 65536:
            raise ValueError("Too many membership classes")
        block[part.mask] = len(members) + inverse
        members.extend(members[int(i)] + (part.name,) for i in previous)
    tags[labels == 0] = 0
    return tags, members


@dataclass
class Footprints:
    scans: list
    members: list[tuple[str, ...]]
    results: list

    def exposure(self, *roles: str) -> dict:
        """Count positions in the displayed window, keeping center and side hits distinct."""
        ids = [i for i, group in enumerate(self.members) if all(name in group for name in roles)]
        result = {}
        if not ids:
            return result
        for scan, counts in zip(self.scans, self.results, strict=True):
            center, side = counts[:, :, ids].sum(axis=2).T
            hits = center + side
            if not hits.any():
                continue
            peak = int(hits.argmax())
            result[scan["id"]] = dict(
                center=(np.flatnonzero(center) + 1).tolist(),
                sidesOnly=(np.flatnonzero((center == 0) & (side > 0)) + 1).tolist(),
                peak=peak + 1,
                peakSamples=int(hits[peak]),
            )
        return result


def trace(study: RegionalBundle, region, state, sources: list[Occupancy], labels, presets, extra):
    paths = {path["id"]: path for path in region["sweeps"]}
    scans: list[dict] = []
    for p in presets:
        sweep = paths[p["id"]]
        scans.append(
            dict(
                id=p["id"],
                pose=p["pose"],
                steps=sweep["steps"],
                window=p.get("displayZoomWindowMm") if sweep["kind"] != "registered" else None,
                elevation=sweep["console"]["elevation"],
            )
        )
    scans.extend(dict(v) for v in extra if v["preset"] in {p["id"] for p in presets})
    tags, groups = memberships(sources[0].grid, sources, labels)
    header = dict(
        dims=region["dims"],
        spacing=region["spacing"],
        origin=region["origin"],
        fine=region.get("fine", False),
        skins=[
            base64.b64encode(study.read(f)).decode()
            for f in state.get("skinMeshes", region["skinMeshes"])
        ],
        scans=scans,
        classes=len(groups),
    )
    raw = json.dumps(header, separators=(",", ":")).encode() + b"\n" + tags.tobytes()
    rows = json.loads(
        subprocess.run(["node", str(RAYS)], input=raw, stdout=subprocess.PIPE, check=True).stdout
    )
    result = []
    for scan, positions in zip(scans, rows, strict=True):
        counts = np.asarray([x["counts"] for x in positions], dtype=np.int64)
        if counts.shape != (len(scan["steps"]), 2, len(groups)):
            raise ValueError(f"Malformed beam screen for {scan['id']}")
        result.append(counts)
        scan["origins"] = [x["origin"] for x in positions]
    return Footprints(scans, groups, result)
