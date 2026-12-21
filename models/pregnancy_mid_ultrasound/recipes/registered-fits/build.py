"""Replay the coupled surface fits on exact native inputs. Write only to a fresh study."""

import argparse
import json
from pathlib import Path

from arch_fit import arches
from fit_surface import AXES, OWNER, ROOT, export, local
from pelvic_fit import pelvic
from thoracic_context import surroundings

from assetkit.registry import AssetRegistry, BytePin, ExportRef
from med_assets.artifacts import repo_file, unique_keys, verify_bytes
from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

HERE = Path(__file__).resolve().parent


def inputs():
    spec = json.loads((HERE / "inputs.json").read_bytes(), object_pairs_hook=unique_keys)
    original = json.loads((OWNER / "trunk-fit-r01.json").read_bytes())["frame"][1]
    if AXES.tolist() != original:
        raise ValueError("Mid-trimester frame changed")
    library = AssetRegistry.discover(ROOT)
    meshes = {}
    for role, item in spec.items():
        asset, rev = item["export"].split("@")
        revision, name = rev.split(":")
        ref = ExportRef(asset=asset, revision=revision, export=name)
        exp = library.require_export(ref, expected=BytePin(item["sha256"], item["bytes"]))
        frame = exp.frame
        if (
            exp.local_path is None
            or not frame
            or frame.axes != ("right-handed", "+X right", "+Y anterior", "+Z superior")
        ):
            raise ValueError("Missing owner payload or wrong orientation for " + role)
        path = exp.local_path.relative_to(ROOT).as_posix()
        raw = verify_bytes(repo_file(ROOT, path).read_bytes(), dict(path=path, **item))
        validate_closed_slicer_mesh(raw, path)
        scale = item["mmPerUnit"]
        packed = (frame.convention, frame.units, scale) == ("packed-mesh-mm", "mm", 1.0)
        native = (
            (frame.convention, frame.units) == ("authored-sweep", "scene-unit")
            and frame.case == "authored-pregnancy-20-weeks"
            and frame.millimetres_per_unit == scale == 1.5
        )
        if not (packed or native):
            raise ValueError(f"Unexpected units for {role}")
        meshes[role] = local(raw, scale)
    return meshes


def build(dest):
    if not dest.resolve().is_relative_to((ROOT / ".artifacts").resolve()):
        raise ValueError("Use a fresh study under .artifacts")
    m = inputs()
    changed = arches(m) + surroundings(m) + pelvic(m)
    dest.mkdir(parents=True)
    for name in changed:
        raw = export(m[name])
        validate_closed_slicer_mesh(raw, name)
        (dest / (name + ".mesh")).write_bytes(raw)
    print("Rebuilt", len(changed), "surfaces")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
