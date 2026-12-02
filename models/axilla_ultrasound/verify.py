"""Verify clean-packed axillary shells against the fixed modeled acquisition."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from delivery import read_poses, validate_mesh
from rebuild import OWNER

from med_assets import mesh_topology
from med_assets.ultrasound import mesh_measurement

def unpack(path, scale):
    raw = path.read_bytes()
    validate_mesh(raw, path)
    nv, nf = struct.unpack_from("<2I", raw)
    vertices = np.frombuffer(raw, "<f4", nv * 3, 8).reshape(-1, 3).astype(float) * scale
    faces = np.frombuffer(raw, "<u4", nf * 3, 8 + nv * 12).reshape(-1, 3)
    return vertices, faces


def check_cuts(reference, mesh, poses, frame_indices, scale):
    results = []
    for i in frame_indices:
        pose = poses[i]
        contact = np.asarray(pose["contact"]) * scale
        normal = np.cross(pose["width"], pose["beam"])
        original = mesh_measurement.cut(reference, contact, normal)
        candidate = mesh_measurement.cut(mesh, contact, normal)
        if not len(original) or not len(candidate):
            raise ValueError(f"Missing protected section at frame {i}")
        results.append(
            {
                "frame": i,
                "referenceToCandidate": mesh_measurement.compare(original, candidate),
                "candidateToReference": mesh_measurement.compare(candidate, original),
            }
        )
    return results


def disconnected_vertex_links(faces):
    """A manifold vertex on a closed shell has one connected neighbor cycle."""
    corners = np.concatenate((faces, faces[:, [1, 2, 0]], faces[:, [2, 0, 1]]))
    order = np.argsort(corners[:, 0], kind="stable")
    ordered = corners[order]
    fan_groups = np.split(ordered[:, 1:], np.flatnonzero(np.diff(ordered[:, 0])) + 1)
    separated = 0
    for fan in fan_groups:
        _, indices = np.unique(fan, return_inverse=True)
        components, _ = mesh_topology.connectivity(indices.reshape(-1, 2))
        separated += components != 1
    return separated


def check_port(name, port, config, replay, repeat, baseline, poses, long_axis):
    report = {}
    file = replay / f"{name}.mesh"
    raw = file.read_bytes()
    if raw != (repeat / file.name).read_bytes():
        raise ValueError(f"Clean replays differ for {name}")
    original_raw = (baseline / "scenes" / f"{port['slot']}.mesh").read_bytes()
    if hashlib.sha256(original_raw).hexdigest() != port["previousSha256"]:
        raise ValueError(f"Baseline geometry differs for {name}")
    scale = config["millimetresPerUnit"]
    points, faces = unpack(file, scale)
    with np.load(replay / f"{name}-reference.npz", allow_pickle=False) as dense:
        dense_points = dense["vertices"]
        reference = dense_points[dense["faces"]]
    final = points[faces]
    topology = mesh_topology.topology(points, faces)
    topology["nonmanifoldVertices"] = disconnected_vertex_links(faces)
    turning = mesh_measurement.silhouette(reference, final, config["gates"]["turningPixelsPerMm"])
    distances = {
        "referenceToCandidate": mesh_measurement.compare(reference, final),
        "candidateToReference": mesh_measurement.compare(final, reference),
    }
    projections = mesh_measurement.dot(dense_points, long_axis)
    old_poles = dense_points[[projections.argmin(), projections.argmax()]]
    projections = mesh_measurement.dot(points, long_axis)
    new_poles = points[[projections.argmin(), projections.argmax()]]
    failures = []
    if (
        topology["signedVolumeMm3"] <= 0
        or topology["euler"] != 2
        or topology["components"] != 1
        or any(
            topology[key]
            for key in (
                "openEdges",
                "nonmanifoldEdges",
                "nonmanifoldVertices",
                "misorientedSharedEdges",
                "degenerateTriangles",
                "intersectingNonincidentPairs",
            )
        )
    ):
        failures.append("Expected one closed outward manifold shell")
    if not config["gates"]["triangleRange"][0] <= len(faces) <= config["gates"]["triangleRange"][1]:
        failures.append("Triangle count left the declared range")
    if any(
        row["maxMm"] > config["gates"]["globalBidirectionalMaximumMm"] for row in distances.values()
    ):
        failures.append("3D deviation exceeds the modeled-source limit")
    if turning["maximumDeparturePx"] > config["gates"]["turningSilhouetteMaximumPx"]:
        failures.append("Turning silhouette exceeds one teaching pixel")
    if not np.array_equal(old_poles, new_poles):
        failures.append("Authored long-axis endpoints changed")
    report.update(
        export={
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw),
            "triangles": len(faces),
        },
        doubleCleanReplay=True,
        topology=topology,
        turningSilhouette=turning,
        globalDistance=distances,
        unchangedLongAxisEndpoints=np.array_equal(old_poles, new_poles),
        protectedSections=check_cuts(
            reference, final, poses, config["protectedFrames"], scale
        ),
        failures=failures,
    )
    return report, (points, faces)


def nesting(node, hilum):
    node_vertices, node_faces = node
    hilum_vertices, hilum_faces = hilum
    sections = np.concatenate((node_vertices, hilum_vertices))
    indices = np.concatenate((node_faces, hilum_faces + len(node_vertices)))
    contacts = mesh_topology.self_intersections(sections, indices)
    origin = hilum_vertices[0]
    # A single inner-shell vertex and pairwise disjoint closed surfaces
    # establish containment for a connected inner shell.
    a, b, c = (node_vertices[node_faces] - origin).transpose(1, 0, 2)
    la, lb, lc = (np.linalg.norm(rows, axis=1) for rows in (a, b, c))
    denominator = (
        la * lb * lc + mesh_measurement.dot(a, b) * lc + mesh_measurement.dot(b, c) * la + mesh_measurement.dot(c, a) * lb
    )
    solid_angle = np.arctan2(mesh_measurement.dot(a, np.cross(b, c)), denominator).sum() * 2
    return {
        "intersectingNonincidentPairs": contacts,
        "hilumInteriorWinding": float(solid_angle / (4 * np.pi)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("repeat", type=Path)
    parser.add_argument("baseline_axilla_sweep", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    config = json.loads((OWNER / "reference.json").read_bytes())
    for path, digest in config["acquisitionControlSha256"].items():
        if hashlib.sha256((args.baseline_axilla_sweep / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Control acquisition differs: {path}")
    placement = json.loads((args.replay / "placement.json").read_bytes())
    poses = read_poses(args.baseline_axilla_sweep / "sweep.js")
    outputs, meshes = {}, {}
    for name, port in config["ports"].items():
        outputs[name], meshes[name] = check_port(
            name,
            port,
            config,
            args.replay,
            args.repeat,
            args.baseline_axilla_sweep,
            poses,
            np.asarray(placement["nodeLongAxisRas"]),
        )
    enclosure = nesting(meshes["axillary-node"], meshes["fatty-hilum"])
    with args.receipt.open("x") as stream:
        stream.write(json.dumps({"ports": outputs, "enclosure": enclosure}, indent=2) + "\n")
    if (
        any(row["failures"] for row in outputs.values())
        or enclosure["intersectingNonincidentPairs"]
        or not np.isclose(enclosure["hilumInteriorWinding"], 1)
    ):
        raise SystemExit("Axillary shell gate failed")


if __name__ == "__main__":
    main()
