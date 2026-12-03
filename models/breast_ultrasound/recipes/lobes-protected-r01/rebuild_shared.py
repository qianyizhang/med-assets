"""Rebuild one native HRA lobe surface with both routes' section guards."""

import argparse
import json
from pathlib import Path

import numpy as np
from breast_anatomy import BreastAnatomy
from breast_layers import survey_supine_profile
from delivery import decode_mesh
from held import protected_vertices
from rebuild import HERE, ROOT, apply_stars, contract_stars, identity, read_stars, replay_controls

from med_assets.artifacts import repo_file, verify_bytes, verify_payload

SURVEY = "breast"
FOCUSED = "breast-subareolar"


def load_inputs():
    shared = json.loads((HERE / "shared-inputs.json").read_bytes())
    for path, pin in shared["sources"].items():
        verify_payload(repo_file(ROOT, path), {**pin, "path": path})
    legacy = json.loads((HERE / "inputs.json").read_bytes())
    return shared, legacy


def posed(mesh, route):
    if route == FOCUSED:
        return mesh
    points, faces = mesh
    # Reuse the authored survey profile. Cast the stored native points to
    # float64 before the transform and pack once, as the runtime pose does.
    anatomy = BreastAnatomy({"torso": (points.astype(float), faces)}, {}, None)
    points, faces = survey_supine_profile(anatomy).meshes["torso"]
    return points.astype("<f4"), faces


def build_candidate(work, shared, legacy):
    controls = work / "controls"
    native = legacy["routes"][FOCUSED]
    packed = (controls / f"{FOCUSED}-held.mesh").read_bytes()
    held = decode_mesh(verify_bytes(packed, native["held"]), FOCUSED)
    points, faces = held
    protected = np.zeros(len(points), dtype=bool)
    for route, spec in legacy["routes"].items():
        poses = json.loads((controls / f"{route}-poses.json").read_bytes())
        guarded, _ = protected_vertices(*posed(held, route), spec, poses)
        protected |= guarded

    stars = read_stars(points, native["stars"])
    allowed = stars[~protected[stars].any(axis=1)]
    raw, angle, affected = contract_stars(points, faces, allowed)
    product = shared["candidate"]
    triangles = len(faces) - 2 * len(allowed)
    excluded = len(stars) - len(allowed)
    if (triangles, excluded) != (product["triangles"], product["excludedContractions"]):
        raise ValueError("The shared lobe candidate differs from its reviewed reduction")
    output = work / "mammary-lobes.mesh"
    output.write_bytes(verify_bytes(raw, product))
    report = {
        **identity(raw),
        "triangles": triangles,
        "excludedContractions": excluded,
        "protectedVertices": int(protected.sum()),
        "nativeHeldSha256": native["held"]["sha256"],
        "reviewedStarsSha256": native["stars"]["sha256"],
        "maxChangedSurvivingFaceNormalDegrees": angle,
        "modifiedSurvivingTriangles": affected,
    }
    (work / "rebuild.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args()
    shared, legacy = load_inputs()
    work = args.work.resolve()
    work.mkdir()
    controls = work / "controls"
    replay_controls(args.blender, controls, legacy)
    for route, spec in legacy["routes"].items():
        held = (controls / f"{route}-held.mesh").read_bytes()
        issued, _, _ = apply_stars(held, route, spec)
        (controls / f"{route}-issued.mesh").write_bytes(issued)
    build_candidate(work, shared, legacy)


if __name__ == "__main__":
    main()
