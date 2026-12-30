"""Project a master GLB's named positions into the reviewed teaching layouts.

This is an editing and parity tool. It does not publish, change tracked files,
regenerate normals, or substitute a new topology into a signed assessment.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from assetkit.blobs import read_verified, safe_path
from assetkit.comparison import _matrix
from assetkit.components import NamedSurfaces, identifiers
from assetkit.library import inspect_library
from assetkit.maintenance import source_groups
from med_assets.artifacts import verify_bytes
from med_assets.gallery_recovery import replay_input
from med_assets.glb import decode, encode

ROOT = Path(__file__).resolve().parents[1]


class Layout:
    """The selected static GLBs have a single primitive per named mesh."""

    def __init__(self, raw, spec):
        self.doc, binary = decode(raw)
        self.binary = bytearray(binary)
        parts = spec.parts
        self.native = spec.space == "native-world"
        nodes = NamedSurfaces()
        for node in self.doc["nodes"]:
            if "mesh" in node:
                name = node["name"]
                if name in nodes:
                    raise ValueError(f"Repeated node: {name}")
                nodes[name] = node
                nodes.identify(name, node.get("extras"))
        worlds = {}

        def visit(i, parent):
            if i in worlds:
                raise ValueError("Repeated node in selection")
            node = self.doc["nodes"][i]
            worlds[i] = parent @ _matrix(node)
            for child in node.get("children", []):
                visit(child, worlds[i])

        scenes = self.doc["scenes"]
        # Eye courses use disjoint R and L scenes. Visit both without merging
        # them or changing the default scene in either delivery.
        for scene in scenes if self.native else [scenes[self.doc.get("scene", 0)]]:
            for root in scene["nodes"]:
                visit(root, np.eye(4))
        aliases = identifiers(nodes)
        if missing := set(parts) - aliases.keys():
            raise ValueError(f"Missing or ambiguous parts: {sorted(missing)}")
        self.positions = {}
        self.indices = {}
        self.bounds = {}
        self.frames = {}
        for part in parts:
            node = nodes[aliases[part]]
            mesh = self.doc["meshes"][node["mesh"]]
            (primitive,) = mesh["primitives"]
            if primitive.get("targets") or "skin" in node or primitive.get("mode", 4) != 4:
                raise ValueError("Expected static triangles")
            self.frames[part] = worlds[self.doc["nodes"].index(node)]
            self.positions[part] = self.array(primitive["attributes"]["POSITION"], "VEC3")
            self.indices[part] = self.array(primitive["indices"], "SCALAR")
            self.bounds[part] = self.doc["accessors"][primitive["attributes"]["POSITION"]]

    def array(self, index, kind):
        a = self.doc["accessors"][index]
        v = self.doc["bufferViews"][a["bufferView"]]
        width = 3 if kind == "VEC3" else 1
        dtype = np.dtype({5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]])
        offset = a.get("byteOffset", 0)
        stride = v.get("byteStride", dtype.itemsize * width)
        if (
            a["type"] != kind
            or "sparse" in a
            or a.get("normalized")
            or (dtype.kind == "f") != (width == 3)
            or v.get("buffer", 0)
            or offset + (a["count"] - 1) * stride + width * dtype.itemsize > v["byteLength"]
        ):
            raise ValueError("Unsupported selection accessor")
        return np.ndarray(
            (a["count"], width),
            dtype,
            self.binary,
            offset=v.get("byteOffset", 0) + offset,
            strides=(stride, dtype.itemsize),
        )

    def world(self, part):
        frame = self.frames[part]
        return self.positions[part] @ frame[:3, :3].T + frame[:3, 3]

    def encode(self):
        for part, points in self.positions.items():
            # Preserve authoring precision of unchanged bounds in the HRA metadata.
            for name, bound in (("min", points.min(0)), ("max", points.max(0))):
                if not np.array_equal(
                    np.asarray(self.bounds[part][name], dtype=points.dtype), bound
                ):
                    self.bounds[part][name] = bound.tolist()
        return encode(self.doc, self.binary, ensure_ascii=True)


def native_rows(master, result, part):
    """Match the oriented corner stream. Never choose a nearest vertex."""
    src, dst = master.indices[part].ravel(), result.indices[part].ravel()
    count = len(master.positions[part])
    if (
        src.shape != dst.shape
        or count != len(result.positions[part])
        or not np.array_equal(np.unique(src), np.arange(count))
        or not np.array_equal(np.unique(dst), np.arange(count))
    ):
        raise ValueError(f"Different native topology: {part}")
    rows = np.empty(count, dtype=int)
    rows[dst] = src
    if not np.array_equal(rows[dst], src):
        raise ValueError(f"Ambiguous native correspondence: {part}")
    # This bound is specific to the checked, common source and native frame.
    # There is no alignment and it does not relax the similarity threshold.
    delta = master.world(part)[rows] - result.world(part)
    if not np.all(np.linalg.norm(delta, axis=1) <= 1e-7):
        raise ValueError(f"Native placement changed: {part}")
    return rows


def project(master, candidate, template, spec):
    """Render vertex positions by source correspondence, preserving all target styles."""
    result = Layout(template, spec)
    for part in spec.parts:
        old, new = master.positions[part], candidate.positions[part]
        if (
            not np.array_equal(master.frames[part], candidate.frames[part])
            or (not master.native and not np.array_equal(master.frames[part], result.frames[part]))
            or old.shape != new.shape
            or not np.isfinite(new).all()
            or not np.array_equal(master.indices[part], candidate.indices[part])
        ):
            raise ValueError(f"Changed frame, index stream or vertex layout: {part}")
        target = result.positions[part]
        if master.native:
            rows = native_rows(master, result, part)
            # Transfer displacement only. Keep the original local representation,
            # including mirrored transforms and small differences due to baking.
            moved = np.any(new[rows] != old[rows], axis=1)
            if moved.any():
                delta = (candidate.world(part) - master.world(part))[rows[moved]]
                before = result.world(part)[moved]
                target[moved] += np.linalg.solve(result.frames[part][:3, :3], delta.T).T
                shift = result.world(part)[moved] - before
                if not np.all(np.any(shift, axis=1)) or not np.all(
                    np.linalg.norm(shift - delta, axis=1) <= 1e-7
                ):
                    raise ValueError(f"Edit exceeded native precision: {part}")
            continue
        # Teeth have seam splits in the master and welded vertices in the dental study.
        # The compact skeleton also omits some vertices from the full-resolution ribs.
        if np.array_equal(old, target):
            target[:] = new
        else:
            mapping = {}
            for i, point in enumerate(old):
                prev = mapping.setdefault(tuple(point), i)
                if not np.array_equal(new[prev], new[i]):
                    raise ValueError(f"Split seam in {part}")
            if any(tuple(point) not in mapping for point in target):
                raise ValueError(f"Selection contains non-source positions: {part}")
            rows = np.array([mapping[tuple(point)] for point in target])
            if set(map(tuple, old[np.any(old != new, axis=1)])) - set(map(tuple, target)):
                raise ValueError(f"Edited vertex absent from a selection: {part}")
            target[:] = new[rows]
    return result.encode()


def inputs(group, exports):
    def payload(key):
        row = exports[key]
        return read_verified(
            ROOT, row.get("checkoutPath", row["path"]), row["sha256"], row["bytes"]
        )

    spec = group.projection
    if spec.master in group.exports:
        master = payload(spec.master)
    else:
        pin = json.loads(safe_path(ROOT, spec.master).read_bytes())["source"]
        master = verify_bytes(replay_input(ROOT, pin).read_bytes(), pin)
    targets = {Path(exports[k]["path"]).name: payload(k) for k in group.exports}
    if len(targets) != len(group.exports):
        raise ValueError("Repeated output filename")
    return master, targets


def check(spec, source, templates):
    """Move one shared coordinate per part. All other attributes stay in their own layout."""
    master = Layout(source, spec)
    edit = Layout(source, spec)
    choices = {key: set(map(tuple, values)) for key, values in master.positions.items()}
    for raw in templates.values():
        if not master.native:
            layout = Layout(raw, spec)
            for key, values in layout.positions.items():
                choices[key].intersection_update(map(tuple, values))
        if project(master, master, raw, spec) != raw:
            raise ValueError(f"{spec.name}: clean output differs from reviewed bytes")
    for key, old in master.positions.items():
        edit.positions[key][np.all(old == min(choices[key]), axis=1), 0] += 0.0001
    for raw in templates.values():
        actual = Layout(project(master, edit, raw, spec), spec)
        expected = Layout(raw, spec)
        for key, values in expected.positions.items():
            if master.native:
                # Check the edit in world space by face corner, independently
                # of the vertex map used for projection. Restore for byte parity.
                src = master.indices[key].ravel()
                dst = expected.indices[key].ravel()
                wanted = (edit.world(key) - master.world(key))[src]
                movement = (actual.world(key) - expected.world(key))[dst]
                if not np.any(wanted) or not np.allclose(movement, wanted, rtol=0, atol=1e-7):
                    raise ValueError(f"Native edit did not propagate: {key}")
                if np.any(movement[~np.any(wanted, axis=1)]):
                    raise ValueError(f"Unrelated coordinates moved: {key}")
                actual.positions[key][:] = values
            else:
                values[np.all(values == min(choices[key]), axis=1), 0] += 0.0001
        if actual.encode() != expected.encode():
            raise ValueError(f"{spec.name}: edit did not propagate to the exact expected positions")
    name = spec.parts[0]
    edit.indices[name][0, 0] ^= 1
    try:
        project(master, edit, next(iter(templates.values())), spec)
    except ValueError as exc:
        if "index stream" not in str(exc):
            raise
    else:
        raise ValueError("Changed topology was accepted")
    print(
        f"{spec.name}: {len(spec.parts)} parts, {len(templates)} exact layouts, edit propagated, incompatible indices rejected"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", help="One projection name. By default verify all.")
    parser.add_argument("--edited", type=Path, help="Working master GLB with fixed vertex order")
    parser.add_argument("--output", type=Path, help="Fresh review directory for a single group")
    args = parser.parse_args()
    if args.edited and not args.output or args.output and not args.group:
        parser.error("Use --group and --output with a candidate")
    groups = [
        g
        for g in source_groups(ROOT)
        if g.projection and (not args.group or args.group == g.projection.name)
    ]
    if not groups:
        parser.error("No matching projection")
    exports = {e["key"]: e for a in inspect_library(ROOT)["items"] for e in a["exports"]}
    for group in groups:
        spec = group.projection
        raw, templates = inputs(group, exports)
        check(spec, raw, templates)
        if args.output:
            master = Layout(raw, spec)
            candidate = Layout(args.edited.read_bytes(), spec) if args.edited else master
            if args.output.exists() or args.output.is_symlink():
                raise FileExistsError("Use a fresh output directory")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=args.output.parent) as folder:
                stage = Path(folder) / "review"
                stage.mkdir()
                for name, data in templates.items():
                    (stage / name).write_bytes(project(master, candidate, data, spec))
                stage.rename(args.output)


if __name__ == "__main__":
    main()
