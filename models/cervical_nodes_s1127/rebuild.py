"""Rebuild the HRA-adapted bilateral cervical teaching nodes in native s1127 voxels."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from build_abdomen import contact_point
from build_study import body_surface, volume
from display_body import atlas
from prepare_scenes import mesh_bytes

from models.axilla_ultrasound.rebuild_atlas import (
    capsule_field,
    named_surface,
    oriented_placement,
    reduce_surface,
    seal_capsule,
)

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]


def read_placement():
    return json.loads((OWNER / "placement.json").read_bytes())


def read_exact(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin["sha256"] or len(raw) != pin["bytes"]:
        raise ValueError(f"Frozen input identity differs: {path}")
    return raw


def read_case(case, config):
    grid = config["voxelGrid"]
    ct_input = config["contrastCt"]
    return volume(
        case / ct_input["path"],
        ct_input["sha256"],
        "<i2",
        tuple(grid["shape"]),
        np.asarray(grid["rasMmFromVoxel"]),
    )


def check_poses(ct, config):
    shell, _, _ = body_surface(ct)
    for name, frame in config["chapters"].items():
        axes = np.array([frame["width"], frame["beam"]])
        target = np.asarray(frame["targetVoxel"])
        if frame["frame"] != 12 or not np.allclose(axes @ axes.T, np.eye(2), atol=1e-12):
            raise ValueError(f"Invalid saved frame or projection axes: {name}")
        actual = contact_point(target, axes[1], shell)
        if not np.allclose(actual, frame["contact"], rtol=0, atol=1e-7):
            raise ValueError(f"Frozen CT-surface contact changed: {name}")


def placed(surface, registration, config):
    points, triangles = surface
    superior = np.array([0, 0, 1])
    hilar = np.asarray(registration["hilarDirectionRas"])
    basis = np.column_stack((superior, np.cross(hilar, superior), hilar))
    if np.linalg.det(basis) != 1:
        raise ValueError("Expected a right-handed, orthonormal node registration")
    return points @ basis.T / config["millimetresPerUnit"] + registration["anchorVoxel"], triangles


def build(case, output, references):
    config = read_placement()
    for pin in config["repositoryInputs"]:
        read_exact(REPO / pin["path"], pin)
    donor = config["donor"]
    document, binary = atlas(REPO / donor["path"], donor["sha256"])
    capsule, faces = named_surface(document, binary, donor["capsule"])
    check_poses(read_case(case, config), config)

    output.mkdir(parents=True)
    reference_dir = output / "references"
    if references:
        reference_dir.mkdir()

    for side, registration in config["sides"].items():
        basis, origin, scale = oriented_placement(
            capsule, {**config["sourceOrientation"], "spanMm": registration["spanMm"]}
        )
        local_capsule = (capsule @ basis.T - origin) * scale
        acoustic = config["acousticEnvelope"]
        closed = capsule_field(
            *seal_capsule(local_capsule, faces), acoustic["pitchMm"], acoustic["smoothingGridSigma"]
        )
        hilar = config["modeledHilum"]
        internal = closed[0] * np.asarray(hilar["axisScale"]) + hilar["offsetMm"], closed[1]
        for label, dense in (("cortex", closed), ("fatty-hilum", internal)):
            filename = f"{side}-{label}.mesh"
            reduced = reduce_surface(*dense, config["triangleTargets"][label])
            (output / filename).write_bytes(mesh_bytes(*placed(reduced, registration, config)))
            if references:
                # Use the dense authored shell before simplification for independent cuts.
                (reference_dir / filename).write_bytes(
                    mesh_bytes(*placed(dense, registration, config))
                )
        if references:
            (reference_dir / f"{side}-hra-capsule.mesh").write_bytes(
                mesh_bytes(*placed((local_capsule, faces), registration, config))
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    parser.add_argument("--references", action="store_true")
    args = parser.parse_args()
    build(args.case, args.work, args.references)


if __name__ == "__main__":
    main()
