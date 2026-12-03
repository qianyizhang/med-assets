"""Rebuild the authored simple cyst from the pinned left HRA registration."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from breast_anatomy import AnteriorSurface, concatenate, select_faces
from build_breast import footprint_hits
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from trimesh import Trimesh
from trimesh.creation import icosphere

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXPORTS = REPO / "models/breast_ultrasound/exports"
MM_PER_UNIT = 1.5
SEMIAXES_MM = np.array([6.0, 5.0, 4.0])
POSE_INCLINATION = np.array([0.31119, -1.0, -0.53326])
PROBE_WIDTH_MM = 16.0
ELEVATION_HALF_MM = 5.0
FIELD_WIDTH_MM = 29.0
FIELD_DEPTH_MM = 35.0
FRAME_COUNT = 25
SAVED_FRAME = 12
STEP_MM = 0.04
CYST_DEPTH_FROM_SKIN_MM = 17.0
PORTS = {
    "torso": (
        "torso-shared-r01/torso.mesh",
        "cc5312ccdaee5bae3b8a78e271b7562eeeaa2e1a8f49f33a04eaa105188d8bce",
    ),
    "nipple": (
        "r02/nipple.mesh",
        "516c73cfe90589957692457e268f88837600838dc1c1e26061d1a1497343d697",
    ),
    "areola": (
        "areola-focused-r01/areola.mesh",
        "8463294683db6ebb1bef582406be7aded0de12d3523e72564d6fb0ee4a23ea4f",
    ),
    "fat": (
        "fat-shared-r01/breast-fat.mesh",
        "ad16c399f033a773921ef1a4372c6b57f4adc370c81abbd9a6f55105e00e20c9",
    ),
}


def source_mesh(name):
    relative, expected = PORTS[name]
    path = EXPORTS / relative
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Source digest changed: {path}")
    return decode_mesh(raw, path)


def frames():
    torso, nipple, areola = [source_mesh(name) for name in ("torso", "nipple", "areola")]
    left = nipple[0][nipple[0][:, 0] < 0]
    apex = left[left[:, 1] >= left[:, 1].max() - 0.15].mean(0, dtype=np.float64)
    site = apex + np.array([0.0, 0.0, 10.0 / MM_PER_UNIT])
    site[1] = AnteriorSurface(*torso).contact(site[0], site[2])[1]
    beam = POSE_INCLINATION / np.linalg.norm(POSE_INCLINATION)
    radial = np.array([0.0, 0.0, 1.0]) - beam[2] * beam
    radial /= np.linalg.norm(radial)
    antiradial = np.cross(beam, radial)
    vertices, faces = concatenate([torso, nipple, areola])
    local = np.all(np.abs(vertices[faces] - site) < [18, 18, 18], axis=(1, 2))
    exterior = select_faces(vertices, faces, local)
    lateral = np.linspace(-PROBE_WIDTH_MM / 2, PROBE_WIDTH_MM / 2, 41)
    elevation = np.linspace(-ELEVATION_HALF_MM, ELEVATION_HALF_MM, 25)
    gaps = []
    for width in (radial, antiradial):
        normal = np.cross(width, beam)
        for index in range(FRAME_COUNT):
            shift = (index - SAVED_FRAME) * STEP_MM / MM_PER_UNIT
            pose = {"contact": site + shift * normal, "width": width, "beam": beam}
            gaps.append(footprint_hits(exterior, pose, lateral, elevation))
    standoff = min(map(np.min, gaps)) - 0.12
    contact = site + beam * standoff / MM_PER_UNIT
    seated_gaps = np.asarray(gaps) - standoff
    if seated_gaps.min() < 0 or seated_gaps.max() > 4:
        raise ValueError("Expected a coupled aperture with at most 4 mm gel across both scans")
    poses = [
        {
            "contact": contact.tolist(),
            "width": width.tolist(),
            "beam": beam.tolist(),
            "fieldWidthMm": FIELD_WIDTH_MM,
            "fieldDepthMm": FIELD_DEPTH_MM,
            "probeWidthMm": PROBE_WIDTH_MM,
        }
        for width in (radial, antiradial)
    ]
    depth = CYST_DEPTH_FROM_SKIN_MM - standoff
    center = contact + beam * depth / MM_PER_UNIT
    return center, np.column_stack((radial, antiradial, beam)), {
        "leftPapillaryApex": apex.tolist(),
        "superiorSurfaceOffsetMm": 10.0,
        "skinSite": site.tolist(),
        "probeGapMm": [float(seated_gaps.min()), float(seated_gaps.max())],
        "centralCystDepthMm": float(depth),
        "pose": poses,
    }


def rebuild(output):
    center, axes, _ = frames()
    sphere = icosphere(subdivisions=3)
    vertices = center + (sphere.vertices * (SEMIAXES_MM / MM_PER_UNIT)) @ axes.T
    faces = sphere.faces
    shell = Trimesh(vertices=vertices, faces=faces, process=False)
    if not shell.is_volume or shell.euler_number != 2 or len(shell.split()) != 1:
        raise ValueError("Expected one outward, closed cyst envelope")
    output.mkdir(parents=True, exist_ok=True)
    target = output / "cyst.mesh"
    target.write_bytes(mesh_bytes(vertices, faces))
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(rebuild(args.output))
