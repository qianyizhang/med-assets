"""Build the RGC-007 native torso candidate and its axilla blend weights."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pymeshlab
from breast_anatomy import AnteriorSurface, FEMALE_SKIN_SHA, mesh_for, select_faces, wall_front
from breast_compression import refine_contact_skin
from display_body import ROOT, atlas
from fit_abdomen import mesh_graph, ramp
from prepare_scenes import mesh_bytes
from scipy.sparse.csgraph import connected_components, dijkstra

POSES = {
    "breast": "e55ed449805a961492caa6ebf45e4bc68b71e6b6dfea038d5726fd34073ca2af",
    "breast-subareolar": "55c6fd17756350ac635a35a1c0921f9a98d916f26d2f0335665a51d1c0dc7750",
    "axilla": "c9d154f2d58f2e46cc31d5c2eee0765a63d73c047ef807690599dd7aee58fd8b",
}
TARGET_FACES = 149800


def survey_positions(vertices):
    x, y, z = vertices.T
    regional = np.exp(-((x - 76) / 64) ** 6 - ((z - 290) / 76) ** 6)
    moved = vertices.copy()
    moved[:, 1] = y - 0.38 * regional * np.maximum(y - wall_front(-15, x, z), 0)
    return moved


def protected_faces(centers):
    protected = np.zeros(len(centers), dtype=bool)
    for route, expected in POSES.items():
        path = ROOT / "experiments/ultrasound-sweep/gallery-discovery" / f"{route}.zip"
        with ZipFile(path) as archive:
            raw = archive.read("poses.json")
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"{route} pose bytes differ from the accepted acquisition")
        poses = json.loads(raw)
        poses = poses["poses"] if isinstance(poses, dict) else poses
        points = survey_positions(centers) if route == "breast" else centers
        for frame in poses:
            origin, width, beam = (np.asarray(frame[k]) for k in ("contact", "width", "beam"))
            rig = frame["contactRig"]
            delta = (points - origin) * 1.5
            lateral, elevation, depth = (
                np.einsum("ij,j->i", delta, axis) for axis in (width, np.cross(beam, width), beam)
            )
            # Include the deepest native rim that moves under the seated probe.
            protected |= (
                (abs(lateral) < rig["faceWidthMm"] / 2 + 4)
                & (abs(elevation) < rig["faceElevationMm"] / 2 + 4)
                & (depth > np.min(rig["surfaceMm"]) - 5)
                & (depth < 5)
            )
    return protected


def axilla_weights(vertices, faces, contact):
    # Same geodesic arm/trunk distinction as expose_axilla, on the final topology.
    x, _, z = vertices.T
    graph = mesh_graph(vertices, faces)
    below = np.flatnonzero(z < 239)
    _, labels = connected_components(graph[below][:, below], directed=False)
    regions = [below[labels == i] for i, count in enumerate(np.bincount(labels)) if count > 500]
    if len(regions) != 3:
        raise ValueError("Expected two arms and trunk below the axillary folds")
    right = max(regions, key=lambda region: np.median(x[region]))
    trunk = min(regions, key=lambda region: abs(np.median(x[region])))
    arm_distance = dijkstra(graph, indices=right, min_only=True)
    trunk_distance = dijkstra(graph, indices=trunk, min_only=True)
    preference = np.subtract(
        trunk_distance, arm_distance, out=np.zeros_like(trunk_distance),
        where=np.isfinite(trunk_distance) & np.isfinite(arm_distance),
    )
    weight = ramp((preference + 17) / 67) * ramp((x - 78) / 44) * ramp((425 - z) / 65)
    weight[right] = 1
    weight[trunk] = 0
    weight *= ramp((np.linalg.norm(vertices - contact, axis=1) - 18) / 30)
    return np.rint(weight * 255).astype("uint8")


def build(skin):
    document, binary = atlas(skin.resolve(), FEMALE_SKIN_SHA)
    vertices, faces = mesh_for(document, binary, "VH_F_skin")
    vertices, faces = select_faces(vertices, faces, (vertices[faces, 2] > 112).all(axis=1))
    vertices, inverse = np.unique(vertices, axis=0, return_inverse=True)
    faces = inverse[faces]
    contact = AnteriorSurface(vertices, faces).contact(110, 350)
    vertices, faces = refine_contact_skin(vertices, faces, np.array([84, 13, 315]), radius=107)
    keep = protected_faces(vertices[faces].mean(axis=1))
    reducer = pymeshlab.MeshSet()
    reducer.add_mesh(pymeshlab.Mesh(vertices, faces.astype(np.int32), f_scalar_array=keep.astype(float)))
    reducer.compute_selection_by_condition_per_face(condselect="fq < 0.5")
    reducer.meshing_decimation_quadric_edge_collapse(
        targetfacenum=int(TARGET_FACES - keep.sum()), selected=True,
        preserveboundary=True, preservenormal=True, preservetopology=True,
        qualitythr=0.4, optimalplacement=True,
    )
    result = reducer.current_mesh()
    vertices, faces = result.vertex_matrix(), result.face_matrix()
    if len(faces) != TARGET_FACES:
        raise ValueError(f"Unexpected final face count: {len(faces)}")
    return mesh_bytes(vertices, faces), axilla_weights(vertices, faces, contact).tobytes()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    torso, weights = build(args.skin)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "torso.mesh").write_bytes(torso)
    (args.output / "axilla-weights.u8").write_bytes(weights)
