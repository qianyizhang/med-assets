"""Rebuild the smooth right-lobe companion to the two worked thyroid sections."""

import argparse
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np

PACKAGE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    original = runpy.run_path(str(PACKAGE / "rebuild.py"))
    if (
        bpy.app.build_hash != b"fab76e95306d"
        or original["digest"](original["DONOR"]) != original["DONOR_SHA"]
    ):
        parser.error("Use the pinned Blender build and hydrated s1127 r04 donor")
    args.output.mkdir(parents=True)
    # Fixed ring and face order keeps the packed export byte-identical on replay.
    sectors, bands = 48, 24
    unit = [(0.0, 0.0, -1.0)]
    for latitude in range(1, bands):
        phi = np.pi * latitude / bands - np.pi / 2
        for longitude in range(sectors):
            theta = 2 * np.pi * longitude / sectors
            unit.append((np.cos(phi) * np.cos(theta), np.cos(phi) * np.sin(theta), np.sin(phi)))
    north = len(unit)
    unit.append((0.0, 0.0, 1.0))
    faces = []
    for sector in range(sectors):
        current, following = 1 + sector, 1 + (sector + 1) % sectors
        faces.append((0, following, current))
        for _ in range(bands - 2):
            faces.extend(
                [
                    (current, following, following + sectors),
                    (current, following + sectors, current + sectors),
                ]
            )
            current += sectors
            following += sectors
        faces.append((north, current, following))
    # The worked transverse and longitudinal ellipses use 6 pixels per mm.
    axes = np.array([24, 33, 42]) / 6
    points = original["CENTER"] + np.asarray(unit) * axes
    path = args.output / "worked-nodule.mesh"
    original["write_mesh"](path, points, np.asarray(faces))
    points, faces = original["read_mesh"](path)
    lesion, topology = original["check_topology"](points, faces, 1)
    host = original["tree_for"](*original["read_mesh"](original["DONOR"]))
    clearance = original["clearance"](host, lesion, points, 0.85)
    axial = original["section_span"](points, faces, 2)
    longitudinal = original["section_span"](points, faces, 0)
    spans = [axial[0], axial[1], longitudinal[2]]
    if not np.allclose(spans, axes * 2, atol=0.04):
        raise ValueError(f"Mesh section spans differ from the worked feature geometry: {spans}")
    receipt = {
        "sha256": original["digest"](path),
        "bytes": path.stat().st_size,
        "blenderBuild": bpy.app.build_hash.decode(),
        "donorSha256": original["DONOR_SHA"],
        "transverseWidthApAndLongitudinalLengthMm": spans,
        "minimumLobeClearanceMm": clearance,
        **topology,
    }
    (args.output / "geometry.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
