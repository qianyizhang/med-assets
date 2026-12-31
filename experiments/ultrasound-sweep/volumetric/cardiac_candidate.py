"""Build a separate mid-trimester Workbench candidate from a sealed study."""

import argparse
import json
import zlib
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from detail_grid import Grid
from mid_pregnancy import MID, layer
from scipy import ndimage as nd

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound.ledger import digest, encode
from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh
from sites.workbench.validation.bake_regional_volumes import unpack
from sites.workbench.validation.raster import Raster
from sites.workbench.volumetric import RegionalBundle

ROOT = Path(__file__).resolve().parents[3]
OWNER = ROOT / "models/pregnancy_mid_ultrasound"
REV = "cardiac-parts-r02"
PINS = json.loads((ROOT / "packages/ultrasound-runtime/regional/cardiac.json").read_bytes())
BASE = PINS["baseline"]
# (display role, acoustic parent, color). Different labels share the issued
# acoustic parameters of the matching material rather than inventing new settings.
PARTS = {
    67: ("fetal-heart-wall", 67, "#ac483e"),
    69: ("ventricular-septum", 69, "#cb7260"),
    85: ("great-vessel-wall", 85, "#cf9079"),
    73: ("aortic-outflow", 73, "#ec775a"),
    74: ("pulmonary-outflow", 74, "#539ad5"),
    75: ("superior-vena-cava", 75, "#918be3"),
    108: ("left-superior-pulmonary-vein", 75, "#bb668c"),
    109: ("left-inferior-pulmonary-vein", 75, "#cf82a2"),
    110: ("right-superior-pulmonary-vein", 75, "#a7567a"),
    111: ("right-inferior-pulmonary-vein", 75, "#e190a2"),
    112: ("pulmonary-vein-walls", 85, "#b37082"),
    113: ("left-papillary-relief", 67, "#cf775b"),
    114: ("right-papillary-relief", 67, "#bf8262"),
    100: ("left-ventricle", 68, "#cb5047"),
    101: ("right-ventricle", 68, "#447fbe"),
    102: ("left-atrium", 68, "#f6a080"),
    103: ("right-atrium", 68, "#77c4ed"),
    104: ("moderator-band", 67, "#edc68f"),
    105: ("ductus-arteriosus", 74, "#79bdc4"),
    106: ("left-pulmonary-branch", 76, "#60a8b6"),
    107: ("right-pulmonary-branch", 76, "#6eb8b2"),
}


VALVES = {
    70: ("mitral", 70, "#f3dda7"),
    71: ("tricuspid", 71, "#ded69b"),
    115: ("aortic", 70, "#ffcc85"),
    116: ("pulmonary", 71, "#f9db9d"),
}


def assembly(filling):
    roles = PARTS.copy()
    for code, (name, parent, color) in VALVES.items():
        state = "open" if filling == (code in (70, 71)) else "closed"
        roles[code] = (f"{name}-valve-{state}", parent, color)
    return roles


def meshes(filling):
    (asset,) = json.loads((OWNER / "asset.record.json").read_bytes())["assets"]

    def get(rev):
        (row,) = (r for r in asset["revisions"] if r["revisionId"] == rev)
        return {x["id"]: x for x in row["exports"]}

    items = get(REV)
    if set(items) != {role for phase in (False, True) for role, _, _ in assembly(phase).values()}:
        raise ValueError("Unexpected cardiac assembly")
    items = {role: items[role] for role, _, _ in assembly(filling).values()}
    items["fetal-liver"] = get("trunk-fit-r01")["fetal-liver"]
    for role, item in items.items():
        path = item["localPath"]
        raw = verify_bytes(repo_file(OWNER, path).read_bytes(), dict(item, path=path))
        validate_closed_slicer_mesh(raw, role)
        yield role, raw


def check_connections(labels, *, filling=False):
    """Check the final sampled interfaces, including the shared distal junction."""
    # Only tissue IDs in this assembly. Face contact avoids counting diagonal gaps.
    required = {
        100: {70, 69, 115, 113},
        101: {71, 69, 116, 104, 114},
        102: {72, 103, 108, 109, 110, 111},
        103: {72, 75},
        104: {69, 67},
        105: {73, 74},
        106: {74},
        107: {74},
    }
    if filling:
        required[100].add(102)
        required[101].add(103)
    else:
        required[100].add(73)
        required[101].add(74)
    for vein in range(108, 112):
        required[vein] = {102, 112, 65}
    required.update({70: {100, 113}, 71: {101, 114}, 115: {100, 73}, 116: {101, 74}})
    closed = {100: 73, 101: 74} if filling else {100: 102, 101: 103}
    boundaries = nd.find_objects(labels, max_label=116)
    for code in (*required, 73, 74, 75, 69):
        bounds = boundaries[code - 1]
        if bounds is None:
            raise ValueError(f"Missing cardiac label {code}")
        roi = labels[tuple(slice(max(b.start - 1, 0), b.stop + 1) for b in bounds)]
        mask = roi == code
        if nd.label(mask, np.ones((3, 3, 3)))[1] != 1:
            raise ValueError(f"Disconnected cardiac label {code}")
        adjacent = set(np.unique(roi[nd.binary_dilation(mask) & ~mask]))
        if closed.get(code) in adjacent:
            raise ValueError(f"Leak across closed valve on {code}")
        missing = required.get(code, set()) - adjacent
        if code in range(108, 112) and adjacent.intersection({103, 73, 74, 75, 100, 101, 60}):
            raise ValueError(f"Unexpected pulmonary venous connection {code}: {adjacent}")
        if missing or (code in (100, 101, 73, 74, 75, 105) and 60 in adjacent):
            raise ValueError(f"Open or missing cardiac interface {code}: {sorted(missing)}")
        if code in (100, 101) and {100, 101, 73, 74}.intersection(adjacent) - (
            {73} if code == 100 else {74}
        ):
            raise ValueError(f"Unexpected ventricular connection {code}")


def field(layer_meta, raw, parts, filling):
    palette = zlib.decompress(raw)
    lut = np.frombuffer(palette, "u1", count=1024).reshape(256, 4)
    idx = np.frombuffer(palette, "u1", offset=1024).reshape(layer_meta["dims"][::-1])
    if digest(lut[idx].tobytes()) != layer_meta["sha256"]:
        raise ValueError("Unexpected chest labels")
    scene = {"frame": [layer_meta["center"], np.array(layer_meta["axes"]).T]}
    grid = Grid("mid-chest", scene, parts, 0.2, Raster())
    if any(layer_meta[k] != value for k, value in grid.meta.items()):
        raise ValueError("Changed chest registration")
    old = idx.T
    labels = old.copy()
    # Repaint only the original and revised heart. Retain the prior
    # original material assignments for all adjoining structures.
    former = np.isin(old, [67, 68, 69, 70, 71, 73, 74, 75, 76, 85, 86])
    labels[former] = 60
    types = {t["id"]: t for t in layer_meta["tissues"]}
    for code, (role, parent, color) in assembly(filling).items():
        mask = grid.sample(role)
        if not mask.any() or np.any(mask & ~former & ~np.isin(old, [60, 72, 95])):
            raise ValueError(f"Empty or conflicting cardiac mask: {role} {np.unique(old[mask])}")
        if code in VALVES:
            # Seat the commissures inside the pre-existing annular wall.
            mask &= labels != 60
        labels[mask] = code
        types[code] = dict(
            types[parent], id=code, name=role.replace("-", " ").capitalize(), color=color
        )
    # Treat every insert as interior tissue so the epicardial surface
    # cannot move when the valve changes position.
    cardiac = np.isin(labels, list(assembly(filling)))
    labels[(labels == 67) & ~nd.binary_erosion(cardiac, iterations=2)] = 86
    # Keep the atrial flap, replacing the old leaflet planes.
    keep = old == 72
    labels[keep] = old[keep]
    if any(not (labels == code).any() for code in assembly(filling)):
        raise ValueError("Missing final cardiac tissue")
    check_connections(labels, filling=filling)
    if np.array_equal(labels, old):
        raise ValueError("No revised cardiac tissue")
    return layer("mid-chest", labels, grid, list(types.values()))


def revise_region(region, read_payload, *, filling=False):
    details = region["details"]
    (i,) = (i for i, d in enumerate(details) if d["id"] == "mid-chest")
    old = details[i]
    writes = {}
    parts = {}
    display = region["displayMeshes"]
    colors = {role: color for role, _, color in assembly(filling).values()}
    colors["fetal-liver"] = "#ac6052"
    for role, raw in meshes(filling):
        name = f"{MID}/meshes/{digest(raw)[:16]}.mesh"
        writes[name] = raw
        parts[role] = unpack(raw, role)
    display[:] = [
        d
        for d in display
        if d["role"] not in {*parts, "cardiac-blood-space", "mitral-plane", "tricuspid-plane"}
    ]
    for name, role in zip(writes, parts, strict=True):
        display.append(dict(role=role, path=name, color=colors[role]))
    details[i], writes[old["path"]] = field(old, read_payload(old["path"]), parts, filling)
    return writes


def bake(source):
    if source.digest != BASE:
        raise ValueError("Expected the frozen combined study")
    region = source.regions[MID]
    writes = revise_region(region, source.read)
    files = region["payloads"]
    used = {
        m["path"] for variant in [region, *region["variants"]] for m in variant["displayMeshes"]
    }
    for name in list(files):
        if name.endswith(".mesh") and name not in used and name not in region["skinMeshes"]:
            del files[name]
    for name, raw in writes.items():
        files[name] = dict(sha256=digest(raw), bytes=len(raw))
    # Keep original source coordinates and baselines in registration. Both
    # acquisitions pivot on the same registered skin point as the original LVOT.
    contact = source.presets["pregnancy-mid-normal--lvot"]
    for name in ("lvot", "rvot"):
        preset = source.presets["pregnancy-mid-normal--" + name]
        view = PINS["outflows"][name]
        if view["contact"] != contact["pose"]["contact"]:
            raise ValueError("Unregistered outflow contact")
        preset["pose"].update({key: view[key] for key in ("contact", "width", "beam")})
        preset["registration"]["contactDeltaMm"] = contact["registration"]["contactDeltaMm"]
        preset["displayZoomWindowMm"] = view["displayZoomWindowMm"]
        preset["console"].update(PINS["outflowConsole"])
    for item in source.manifest["presets"]:
        capture = item.pop("capture")
        del source.regions[item["regionId"]]["payloads"][capture["path"]]
    return writes


def build(baseline, output):
    if (
        output.exists()
        or output.is_symlink()
        or output.resolve().is_relative_to(baseline.resolve())
    ):
        raise ValueError("A fresh separate destination is required")
    source = RegionalBundle(baseline)
    updates = bake(source)
    with TemporaryDirectory(dir=output.parent) as tmp:
        target = Path(tmp) / "study"
        target.mkdir(mode=0o700)
        for region in source.regions.values():
            for name in region["payloads"]:
                dest = repo_file(target, name, exists=False)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(updates[name] if name in updates else source.read(name))
        # Keep the original generator lineage. The new study has its own digest.
        (target / "manifest.json").write_bytes(encode(source.manifest))
        study = RegionalBundle(target)
        if study.digest != PINS["preCapture"]:
            raise ValueError("Unregistered cardiac build")
        print("Pre-capture", study.digest)
        target.rename(output)


def check_phase_pair(ejection, filling):
    """For this valve-only control, keep the same tissue table and background."""
    a, b = (np.frombuffer(zlib.decompress(data), "u1") for data in (ejection, filling))
    if a.shape != b.shape or not np.array_equal(a[:1024], b[:1024]):
        raise ValueError("Incompatible phase fields")
    delta = a != b
    old = a[delta]
    new = b[delta]
    if not np.all(np.isin(old, list(VALVES)) | np.isin(new, list(VALVES))):
        raise ValueError("Phase change outside the valve masks")
    for code in VALVES:
        if code not in old or code not in new:
            raise ValueError(f"Fixed or missing valve {code}")


def filling_control(baseline, output):
    """Write the alternate chest field and its four matching insert meshes."""
    source = RegionalBundle(baseline)
    if (
        source.digest != BASE
        or output.exists()
        or output.is_symlink()
        or output.resolve().is_relative_to(baseline.resolve())
    ):
        raise ValueError("Use the frozen study and a fresh filling directory")
    region = source.regions[MID]
    ejection = revise_region(deepcopy(region), source.read)
    files = revise_region(region, source.read, filling=True)
    chest = next(item for item in region["details"] if item["id"] == "mid-chest")
    check_phase_pair(ejection[chest["path"]], files[chest["path"]])
    valves = [entry for entry in region["displayMeshes"] if "-valve-" in entry["role"]]
    if len(valves) != 4:
        raise ValueError("Missing alternate valve")
    with TemporaryDirectory(dir=output.parent) as tmp:
        target = Path(tmp) / "control"
        target.mkdir()

        def companion(item):
            raw = files[item["path"]]
            name = Path(item["path"]).name
            (target / name).write_bytes(raw)
            return {**item, "path": name, "fileSha256": digest(raw)}

        registration = encode(
            dict(chest=companion(chest), valves=[companion(valve) for valve in valves])
        )
        if digest(registration) != PINS["filling"]:
            raise ValueError("Unregistered filling control")
        (target / "filling.json").write_bytes(registration)
        print("Filling control", digest(registration))
        target.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--filling-control", action="store_true")
    args = parser.parse_args()
    if args.filling_control:
        filling_control(args.baseline, args.output)
    else:
        build(args.baseline, args.output)
