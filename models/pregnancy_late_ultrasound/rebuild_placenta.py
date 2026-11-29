"""Fit the two joined HRA placental plates to the modeled late maternal wall."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pymeshlab
from display_body import atlas, primitive_stream, ras_from_gltf
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter, minimum_filter

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FIT = HERE / "placenta-fit.json"


def source_shell(source):
    """Weld the coincident basal and chorionic rim without adding faces."""
    doc, binary = atlas(REPO / source["path"], source["sha256"])
    vertices, faces = [], []
    offset = 0
    for name in source["nodes"]:
        (node,) = (node for node in doc["nodes"] if node.get("name") == name)
        if {"matrix", "translation", "scale", "rotation"} & node.keys():
            raise ValueError(f"Unexpected HRA plate node transform: {name}")
        (primitive,) = doc["meshes"][node["mesh"]]["primitives"]
        gltf = primitive_stream(doc, binary, primitive["attributes"]["POSITION"]).reshape(-1, 3)
        points, inverse = np.unique(1000 * ras_from_gltf(gltf), axis=0, return_inverse=True)
        indices = primitive_stream(doc, binary, primitive["indices"]).reshape(-1, 3)
        vertices.append(points)
        faces.append(inverse[indices] + offset)
        offset += len(points)
    joined, index = np.unique(np.concatenate(vertices), axis=0, return_inverse=True)
    if sum(map(len, vertices)) - len(joined) != source["coincidentRimVertices"]:
        raise ValueError("The two source plates no longer share the reviewed rim")
    return joined, index[np.concatenate(faces)]


def fetal_depth_limit(model, settings):
    """Smooth a conservative anterior-wall-to-fetus clearance envelope."""
    axes = [np.arange(lo, hi, settings["samplePitchMm"]) for lo, hi in settings["xzBoundsMm"]]
    x, z = np.meshgrid(*axes, indexing="ij", sparse=True)
    depths = np.arange(*settings["depthSamplingMm"])
    wall = model.placental_patch(x, z)[0]
    fetus = model.fetus((x[..., None], wall[..., None] - depths, z[..., None]))
    buffered = fetus <= settings["fetalFieldBufferMm"]
    first = np.where(
        buffered.any(2),
        depths[buffered.argmax(2)] - settings["depthGuardMm"],
        settings["noContactDepthMm"],
    )
    conservative = minimum_filter(first, size=settings["minimumFilterCells"])
    smooth = gaussian_filter(conservative, sigma=settings["smoothGridSigma"])
    return RegularGridInterpolator(tuple(axes), smooth, bounds_error=True)


def place_shell(vertices, faces, model, config):
    fit = config["transform"]
    plane = np.einsum(
        "ij,vj->vi", fit["termPlaneBasisRas"], vertices - fit["termRimPlaneOriginRasMm"]
    )
    normalized_x = (plane[:, 0] - fit["termUvCenter"][0]) / fit["termUvHalfSpan"][0]
    normalized_z = (plane[:, 2] - fit["termUvCenter"][2]) / fit["termUvHalfSpan"][2]
    degree = fit["polynomialDegree"]
    design = np.stack(
        [
            normalized_x**i * normalized_z**j
            for i in range(degree + 1)
            for j in range(degree + 1 - i)
        ],
        axis=1,
    )
    # A half-turn about the atlas right axis seats the basal plate against the
    # anterior wall while keeping the disc orientation right-handed.
    x = normalized_x * fit["stageHalfSpanMm"][0] + fit["caseCenterXzMm"][0]
    z = -normalized_z * fit["stageHalfSpanMm"][1] + fit["caseCenterXzMm"][1]
    wall = model.placental_patch(x, z)[0]
    basal_trend = np.einsum("vi,i->v", design, fit["basalCurveCoefficients"])
    raw = (plane[:, 1] - basal_trend) * fit["depthScale"] + fit["baselineDepthShiftMm"]
    floor = fit["minimumDepthMm"]
    softness = fit["minimumDepthSoftnessMm"]
    depth = floor + np.logaddexp(0, (raw - floor) / softness) * softness
    cap = fetal_depth_limit(model, config["fetalClearance"])(np.column_stack([x, z]))
    cap_softness = config["fetalClearance"]["capSoftnessMm"]
    depth = cap - np.logaddexp(0, (cap - depth) / cap_softness) * cap_softness
    local = np.column_stack([x, wall - depth, z])
    world = np.einsum("ij,vj->vi", model.rotation, local) + model.stage.centre
    a, b, c = world[faces].transpose(1, 0, 2)
    if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
        faces = faces[:, ::-1]
    return world, faces


def load_config():
    config = json.loads(FIT.read_bytes())
    for entry in config["placementSources"]:
        path = REPO / entry["path"]
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]:
            raise ValueError(f"The modeled stage reference changed: {path}")
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh replay directory")
    args = parser.parse_args()
    config = load_config()
    v, f = source_shell(config["source"])
    vertices, faces = place_shell(v, f, Gestation("late"), config)
    surface = pymeshlab.MeshSet()
    surface.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices, face_matrix=faces.astype(np.int32)))
    surface.meshing_decimation_quadric_edge_collapse(
        targetfacenum=config["triangles"],
        qualitythr=0.30,
        preservetopology=True,
        preservenormal=True,
        planarquadric=False,
        autoclean=True,
    )
    candidate = surface.current_mesh()
    args.output.mkdir(parents=True)
    (args.output / "placenta.mesh").write_bytes(
        mesh_bytes(
            candidate.vertex_matrix() / config["millimetresPerUnit"], candidate.face_matrix()
        )
    )
    np.savez(args.output / "adapted-source.npz", vertices=vertices, faces=faces)


if __name__ == "__main__":
    main()
