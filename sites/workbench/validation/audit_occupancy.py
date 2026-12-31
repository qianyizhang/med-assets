"""Report-only audit of all active regional assemblies. No build, adoption or asset writes."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

from assetkit.guides import read_guides
from assetkit.occupancy import Grid, Occupancy, Relation, compare, components
from assetkit.solids import Solid, measure
from sites.workbench.guides.__main__ import filling_assets
from sites.workbench.regional_player import REPO, SELECTION, selected_study
from sites.workbench.volumetric import RegionalBundle

from .bake_regional_volumes import unpack
from .occupancy_fields import catalog, materials, trace
from .occupancy_review import render
from .occupancy_sections import scan_sections, witness
from .raster import Raster

# Report material evidence separately from the continuous mesh and pre-paint masks.
# Counts are exact. The volume reporting floor is numerical, not an anatomical tolerance.
VOLUME_DECIMALS = 6

# One inspectable example per region. The all-pairs screen never filters by this list.
EXAMPLES = {
    "echo-thorax": ("echo-normal--rv-outflow-section", "aorta-lumen", "pulmonary-artery-lumen"),
    "abdomen-s1233": ("aaa-positive-sac", "aaa-lumen", "ivc"),
    "carotid-neck": ("carotid-normal--right-bifurcation-gray", "right-eca", "right-jugular"),
    "pregnancy-first": ("pregnancy-first-normal--limb-0", "right-arm", "umbilical-cord"),
    "pregnancy-mid": (
        "pregnancy-mid-abnormal--omphalocele-sagittal",
        "wall-altered-cord",
        "wall-membrane",
    ),
    "pregnancy-late": ("pregnancy-late-normal--biometry-head", "cavum", "falx"),
    "breast-left-hra": ("breast-retroareolar-cyst--breast-cyst-anti", "ducts", "target"),
    "thyroid-neck": ("thyroid-normal--thyroid-right-long", "internal-jugular-right", "thyroid"),
    "pregnancy-early": (
        "pregnancy-early-normal--ta-orientation",
        "gestational-rim",
        "gestational-sac",
    ),
}

# Questions for the registered study, never build or promotion criteria. All other
# coexisting pairs are still measured. Missing parts do not yield a successful check.
PROBES: dict[str, list[tuple[str, str, Relation]]] = {
    "pregnancy-first": [
        ("right-arm", "umbilical-cord", "separate"),
        ("umbilical-cord", "fetus", "single-join"),
        ("umbilical-cord", "placenta", "intersect"),
    ],
    "carotid-neck": [
        ("right-cca", "right-jugular", "separate"),
        ("right-eca", "right-jugular", "separate"),
        ("right-ica", "right-jugular", "separate"),
        ("posterior-plaque", "right-ica", "inside"),
    ],
    "abdomen-s1233": [
        ("aaa-lumen", "ivc", "separate"),
        ("calculus-supine", "biliary-lumen", "inside"),
        ("calculus-decubitus", "biliary-lumen", "inside"),
    ],
    "echo-thorax": [("aorta-lumen", "pulmonary-artery-lumen", "separate")],
    "thyroid-neck": [("worked-nodule", "thyroid", "inside")],
    "breast-left-hra": [
        ("left-hilum", "left-capsule", "inside"),
        ("left-abnormal-hilum", "left-abnormal-capsule", "inside"),
    ],
    "pregnancy-early": [("embryo", "gestational-sac", "inside")],
    "pregnancy-mid": [
        ("wall-native-cord", "bio-fetus", "single-join"),
        ("wall-native-cord", "spinal-centers", "separate"),
        ("wall-altered-cord", "wall-membrane", "intersect"),
    ],
    "pregnancy-late": [("cord", "fetus", "single-join"), ("cord", "placenta", "intersect")],
}

INTERFACES = {
    "carotid-neck": [("right-cca", "right-ica"), ("right-cca", "right-eca")],
    "abdomen-s1233": [("aorta", "iliac-right"), ("aaa-lumen", "iliac-right")],
    "pregnancy-mid": [
        ("left-ventricle", "aortic-outflow"),
        ("right-ventricle", "pulmonary-outflow"),
    ],
}


@dataclass
class Part:
    id: str
    role: str
    solid: Solid
    support: Occupancy


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def corroborate(study: RegionalBundle, raster: Raster, pair: dict) -> list[dict]:
    """Independently rasterize a local box, changing pitch, alignment and scan axis."""
    meshes = [unpack(study.read(path), path) for path in pair["parts"]]
    low, high = np.array(pair["boundsMm"]).reshape(2, 3)
    estimates = []
    for order, pitch in [([0, 1, 2], 0.12), ([2, 0, 1], 0.06)]:
        if pair["solid"]["mm3"] < 100:
            pitch /= 2
        start = low[order] - 2.25 * pitch
        dims = np.ceil((high[order] + 2 * pitch - start) / pitch).astype(int)
        cells = 0
        for layer in range(0, dims[2], 40):
            size = [dims[0], dims[1], min(40, dims[2] - layer)]
            origin = start + [0, 0, layer * pitch]
            a, b = (raster.mask(v[:, order], f, origin, pitch, size) for v, f in meshes)
            cells += int(np.count_nonzero(a & b))
        estimates.append(dict(pitch=pitch, order=order, mm3=round(float(cells * pitch**3), 6)))
    return estimates


def volumes(body) -> dict:
    info = measure(body)
    return dict(
        mm3=round(info.mm3, VOLUME_DECIMALS),
        pieces=[round(v, VOLUME_DECIMALS) for v in info.pieces],
        cavities=info.cavities,
    )


def describe(data, key, role, grid, raster, source):
    v, f = unpack(data, role)
    row = dict(role=role, sha256=digest(data), ref=source, triangles=len(f))
    try:
        solid = Solid.from_mesh(grid.frame, v, f)
    except ValueError as error:
        row["unavailable"] = str(error)
        return None, row
    points = (v - grid.origin) / grid.spacing
    row["crossesGrid"] = bool(np.any(points < -0.5) or np.any(points > np.array(grid.dims) - 0.5))
    mask = raster.mask(v, f, np.asarray(grid.origin), np.asarray(grid.spacing), grid.dims)
    support = Occupancy.from_mask(grid, role, mask)
    row["solid"] = volumes(solid.body)
    row["native"] = asdict(components(support.mask))
    row["section"] = witness(support, solid, [(support, solid)])
    return Part(key, role, solid, support), row


def counts(labels, support: Occupancy):
    return {
        str(k): int(n) for k, n in enumerate(np.bincount(labels[support.slices][support.mask])) if n
    }


def pair_measurement(first: Part, second: Part, shared: Occupancy) -> dict | None:
    contact = first.solid.intersection(second.solid)
    if not shared.cells and contact.is_empty():
        return None
    volume = volumes(contact)
    if not shared.cells and not volume["mm3"]:
        return None
    box = None if contact.is_empty() else np.round(contact.bounding_box(), 5).tolist()
    section = (
        witness(
            shared,
            Solid(first.solid.frame, contact),
            [(first.support, first.solid), (second.support, second.solid)],
        )
        if volume["mm3"]
        else None
    )
    return dict(
        roles=[first.role, second.role],
        parts=[first.id, second.id],
        section=section,
        solid=volume,
        boundsMm=box,
        native=asdict(components(shared.mask)),
        uses={},
    )


def questions(frame: str, selected: dict[str, Part], names: dict):
    result = []
    for a, b, relation in PROBES.get(frame, []):
        if a not in names or b not in names:
            continue
        answer = "unavailable"
        if a in selected and b in selected:
            answer = compare(selected[a].support, selected[b].support).check(relation)
        result.append(dict(parts=[a, b], relation=relation, native=answer))
    return result


def boundaries(frame: str, selected: dict[str, Part]):
    for a, b in INTERFACES.get(frame, []):
        if a not in selected or b not in selected:
            continue
        first, second = selected[a], selected[b]
        sample = first.support.interface(second.support)
        gap = first.solid.body.min_gap(second.solid.body, 50.0)
        yield dict(
            parts=[a, b],
            gapMm=round(gap, 6),
            capped=gap >= 50.0,
            interface=asdict(components(sample.mask)),
        )


def valve_key(name):
    return name.removesuffix("-open").removesuffix("-closed")


def active_meshes(region, state, patch, filling):
    """Use the same variant, lesion and optional valve selection as Guides."""
    skin = set(state.get("skinMeshes", region["skinMeshes"]))
    changed = {valve_key(m["role"]): m for m in filling[0]["valves"]} if filling else {}
    for entry in state["displayMeshes"]:
        if entry["path"] in skin or (entry.get("patchId") and entry["patchId"] != patch):
            continue
        replacement = changed.pop(valve_key(entry["role"]), None)
        if replacement:
            yield replacement["role"], "filling/" + replacement["path"]
        else:
            yield entry["role"], entry["path"]
    if changed:
        raise ValueError(f"Unmatched valve replacements: {sorted(changed)}")


def owners(study, region):
    members = [
        m for scope in study.regions[region].scopes for m in scope.members if m.role == "display"
    ]
    return {
        (m.part, m.sha256): (f"{m.ref.asset}@{m.ref.revision}:{m.ref.export}" if m.ref else None)
        for m in [*members, *study.valves]
    }


def configurations(study, region, companion):
    by_selection = defaultdict(list)
    for p in study.presets.values():
        if p["regionId"] == region["id"]:
            by_selection[p.get("variantId"), p.get("patchId")].append(p)
    for (variant, patch), presets in by_selection.items():
        state = region if not variant else next(v for v in region["variants"] if v["id"] == variant)
        yield variant or patch or "base", state, patch, presets, None
        if any(d["id"] == companion[0]["chest"]["id"] for d in state.get("details", [])):
            yield "filling", state, patch, presets, companion


def audit_region(study: RegionalBundle, region, raster, companion, refs, guide):
    frame = region["id"]
    grid = Grid(frame, tuple(region["dims"]), tuple(region["spacing"]), tuple(region["origin"]))
    loaded: dict[str, Part | None] = {}
    parts: dict[str, dict[str, Any]] = {}
    pairs: dict[tuple[str, str], dict | None] = {}
    cases = {}
    focus, left, right = EXAMPLES[frame]
    example = None
    for name, state, patch, presets, filling in configurations(study, region, companion):
        if name in cases:
            raise ValueError("Ambiguous selection " + name)
        views = [p["id"] for p in presets]
        use: dict[str, Any] = dict(stem=state["volumeStem"], patch=patch, presets=views, parts={})
        cases[name] = use
        labels, use["overrides"] = materials(study, grid, region, state, patch, filling)
        selected: dict[str, Part] = {}
        for role, path in active_meshes(region, state, patch, filling):
            key = path
            if key not in loaded:
                raw = filling[1][key] if key.startswith("filling/") else study.read(key)
                ref = refs[role, digest(raw)]
                loaded[key], parts[key] = describe(raw, key, role, grid, raster, ref)
            primary = parts[key]["role"]
            if primary in use["parts"]:
                if use["parts"][primary]["key"] != key:
                    raise ValueError(f"Ambiguous role in {frame}/{name}: {role}")
                use["parts"][primary]["names"].append(role)
                continue
            use["parts"][primary] = dict(key=key, names=[role])
            if (part := loaded[key]) is not None:
                selected[primary] = part
                use["parts"][primary]["materials"] = counts(labels, part.support)
        use["probes"] = questions(frame, selected, use["parts"])
        use["interfaces"] = list(boundaries(frame, selected))
        fps = trace(
            study,
            region,
            state,
            [p.support for p in selected.values()],
            labels,
            presets,
            guide["extra"],
        )
        use["scans"] = {s["id"]: len(s["steps"]) for s in fps.scans}
        if focus in views and not filling:
            scan = next(s for s in fps.scans if s["id"] == focus)
            stop = next(s for s in guide["stops"] if s["scan"] == focus)
            example = dict(
                state=name,
                roles=[left, right],
                view=focus,
                position=stop["position"],
                cuts=scan_sections(scan, [selected[left].solid, selected[right].solid]),
            )
            if frame == "carotid-neck":
                example["branches"] = scan_sections(
                    scan, [selected["right-ica"].solid, selected["right-eca"].solid]
                )
        for role in selected:
            use["parts"][role]["exposure"] = fps.exposure(role)
        for a, b in combinations(sorted(selected.values(), key=lambda p: p.role), 2):
            key = (a.id, b.id)
            if key in pairs and pairs[key] is None:
                continue
            shared = a.support.shared(b.support)
            if key not in pairs:
                pairs[key] = pair_measurement(a, b, shared)
            row = pairs[key]
            if row is not None:
                row["uses"][name] = dict(
                    materials=counts(labels, shared), exposure=fps.exposure(a.role, b.role)
                )
        print(
            frame,
            name,
            len(selected),
            "measured roles",
            sum(use["scans"].values()),
            "positions",
            flush=True,
        )

    if example is None:
        raise ValueError(f"Missing example for {frame}")
    focus_pair = next(
        (
            p
            for p in pairs.values()
            if p and p["roles"] == [left, right] and example["state"] in p["uses"]
        ),
        None,
    )
    if focus_pair and focus_pair["solid"]["mm3"]:
        example["verification"] = corroborate(study, raster, focus_pair)
    example["capture"] = study.presets[focus]["capture"]
    return dict(
        title=region["title"],
        grid=asdict(grid),
        cases=cases,
        parts=parts,
        example=example,
        checkedPairs=len(pairs),
        contacts=[p for p in pairs.values() if p is not None],
    )


def run(root: Path, output: Path):
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(root.resolve()):
        raise ValueError("Use a fresh audit directory outside the input package")
    study = selected_study(root / "study")
    binding = read_guides(REPO)
    if not binding or binding.study != study.digest:
        raise ValueError("Unverified AssetKit guide bindings")
    fill = filling_assets(root / "filling")
    companion = (json.loads(fill["api/filling"]), fill)
    guide = catalog(study)
    if guide["catalog"] != SELECTION["guideCatalog"]:
        raise ValueError("Different Guide catalog")
    if {s["preset"] for s in guide["stops"]} != set(study.presets):
        raise ValueError("Guide coverage differs from the selected presets")
    output.mkdir(parents=True, mode=0o700)
    raster = Raster()
    regions = {}
    for key, region in study.regions.items():
        regions[key] = audit_region(study, region, raster, companion, owners(binding, key), guide)
    report = dict(
        version=1,
        study=study.digest,
        catalog=guide["catalog"],
        filling=SELECTION["filling"],
        stops=guide["stops"],
        regions=regions,
    )
    data = (
        json.dumps(
            report, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        )
        + "\n"
    ).encode()
    (output / "audit.json").write_bytes(data)
    render(study, data, output)
    print(digest(data), len(data), "bytes", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root", type=Path, help="Registered v1 package containing study/ and filling/"
    )
    parser.add_argument("output", type=Path, help="Fresh private folder outside the package")
    args = parser.parse_args()
    run(args.root, args.output)
