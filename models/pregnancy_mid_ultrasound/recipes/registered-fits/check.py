"""Check the coupled assembly in the actual packed precision used at each port."""

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
from arch_fit import AIR, AO, BLOOD, PA, SVC, TR, WALL
from build import inputs
from check_trunk_fit import crossings, unpack
from fit_surface import local, solid
from owner_inputs import fitted_surfaces
from pelvic_fit import BL, ILIAC, MUSCLE, UA
from thoracic_context import LUNG, TY

from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

ROLES = (WALL, BLOOD, AO, PA, SVC, TR, AIR, LUNG, TY, ILIAC, UA, MUSCLE)
# These selectors partition the common blood space. The two arch masks meet distally.
SELECTORS = {(a, b) for a in (WALL, BLOOD) for b in (AO, PA, SVC)} | {(AO, PA)}
# Existing free edges in blood, pulmonary branch selector and local interfaces below the graft.
FIXED = {
    (BLOOD, "mitral-plane"),
    (BLOOD, "tricuspid-plane"),
    (BLOOD, "oval-foramen-flap"),
    (BLOOD, "pulmonary-branches"),
    (WALL, "pulmonary-branches"),
    (PA, "pulmonary-branches"),
}
CORD = "wall-native-cord"
TOL = 1e-6  # mm³


def intersections(scene, before):
    def measure(a, b, other):
        result = a - b if other in {"bio-fetus", "amniotic-cavity"} else a ^ b
        if result.status().name != "NoError":
            raise ValueError(f"Invalid Boolean with {other}")
        return abs(result.volume())

    fixed = {}
    changed = {}
    for a, b in combinations([*ROLES, *(n for n in before if n not in ROLES)], 2):
        if a not in ROLES:
            break
        vol = measure(scene[a], scene[b], b)
        if (a, b) in SELECTORS:
            if vol < 1:
                raise ValueError(f"Disconnected selector {a} / {b}")
        elif (a, b) in FIXED:
            if abs(vol - measure(before[a], before[b], b)) > TOL:
                raise ValueError(f"Moved basal interface {a} / {b}")
            fixed[a, b] = vol
        elif (a, b) == (UA, CORD):
            if not 0 < vol < measure(before[a], before[b], b):
                raise ValueError("Unexpected paired cord terminals")
        elif vol > TOL:
            raise ValueError(f"Unexpected contact or escape {a} / {b}: {vol:.8f} mm³")
        if (a, b) in [(UA, CORD), (UA, "wall-umbilical-vein"), (UA, MUSCLE), (MUSCLE, BL)]:
            changed[a, b] = measure(before[a], before[b], b), vol
    if fixed.keys() != FIXED or len(changed) != 4:
        raise ValueError("Missing protected interfaces")
    for pair, (old, new) in changed.items():
        print(*pair, f"{old:.6f} → {new:.6f} mm³")


def geometry(rebuilt):
    if set(rebuilt) != set(ROLES):
        raise ValueError("Incomplete surface fit")
    source = inputs()
    before = {k: solid(v) for k, v in source.items()}
    result = before.copy()
    for name, raw in rebuilt.items():
        validate_closed_slicer_mesh(raw, name)
        hits = crossings(*unpack(raw), witness=True)
        if hits["pairs"] or hits["flagged"]:
            raise ValueError(f"Surface crossing in {name}")
        mesh = local(raw)
        if not mesh.is_volume:
            raise ValueError(f"Orientation or volume lost in {name}")
        result[name] = solid(mesh)
        if name in {WALL, BLOOD, AO, PA, SVC}:
            # Compare retained triangles by their vertex sets, not after CSG on touching walls.
            old = source[name]
            if mesh.euler_number != old.euler_number:
                raise ValueError("Lost channel or cavity in " + name)
            if basal_faces(mesh) != basal_faces(old):
                raise ValueError("Lower chamber changed in " + name)
        if name in {UA, ILIAC}:
            pair = mesh.split(only_watertight=False)
            if len(pair) != 2 or {np.sign(p.centroid[0]) for p in pair} != {-1, 1}:
                raise ValueError("Missing side in " + name)
            if name == UA and any((solid(p) ^ before[CORD]).volume() <= TOL for p in pair):
                raise ValueError("Detached arterial tip")
    intersections(result, before)
    print("Closed surfaces, transverse and shared-vertex tests, basal grafts and clearances passed")


def basal_faces(mesh):
    tri = mesh.triangles
    return {tuple(sorted(map(tuple, face))) for face in tri[tri[:, :, 2].max(axis=1) < 60.04]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument(
        "--extended", action="store_true", help="Require arch-fit-r02 and all unchanged ports"
    )
    parser.add_argument(
        "--control-root", type=Path, help="Root of the four restored arch-fit-r01 control files"
    )
    args = parser.parse_args()
    rebuilt = {path.stem: path.read_bytes() for path in args.study.glob("*.mesh")}
    registered = fitted_surfaces(extended=args.extended, control_root=args.control_root)
    if rebuilt != registered:
        changed = sorted(
            k for k in rebuilt.keys() | registered.keys() if rebuilt.get(k) != registered.get(k)
        )
        raise ValueError("Rebuilt surfaces differ from the assigned draft: " + ", ".join(changed))
    print("Exact registered matches", len(rebuilt))
    geometry(rebuilt)
