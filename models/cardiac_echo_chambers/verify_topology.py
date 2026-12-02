"""Inspect packed phase witnesses with a separate triangle topology implementation."""

import argparse
import json
from pathlib import Path

import numpy as np
import pymeshlab
import trimesh


def open_part(path: Path) -> tuple[np.ndarray, np.ndarray]:
    data = path.read_bytes()
    vertices, triangles = map(int, np.frombuffer(data, dtype="<u4", count=2))
    if len(data) != 8 + (vertices + triangles) * 12:
        raise ValueError(f"{path} has an invalid packed mesh length")
    xyz = np.frombuffer(data, dtype="<f4", offset=8, count=vertices * 3)
    faces = np.frombuffer(data, dtype="<u4", offset=8 + vertices * 12)
    return xyz.reshape(-1, 3).astype(float), faces.reshape(-1, 3).astype(np.int32)


def measure(path: Path) -> dict:
    xyz, faces = open_part(path)
    mesh = trimesh.Trimesh(xyz, faces, process=False)
    comparison = pymeshlab.MeshSet()
    comparison.add_mesh(pymeshlab.Mesh(vertex_matrix=xyz, face_matrix=faces))
    comparison.apply_filter("compute_selection_by_self_intersections_per_face")
    intersections = int(comparison.current_mesh().selected_face_number())
    components = len(mesh.split(only_watertight=False))
    watertight = bool(mesh.is_watertight)
    winding = bool(mesh.is_winding_consistent)
    volume = float(mesh.volume)
    face_area = float(mesh.area_faces.min())
    return {
        "pass": watertight
        and winding
        and components == 1
        and face_area > 1e-8
        and volume > 0
        and intersections == 0,
        "watertight": watertight,
        "windingConsistent": winding,
        "components": components,
        "minimumTriangleAreaMm2": face_area,
        "volumeMm3": volume,
        "selfIntersectingFaces": intersections,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    receipt = json.loads((args.output / "evidence.json").read_text())
    phases = receipt["phases"]
    ports = {}
    for phase in phases:
        directory = args.output / f"phase-{phase}"
        meshes = sorted(directory.glob("*.mesh"))
        if len(meshes) != receipt["portablePorts"]:
            raise ValueError(f"{directory} has an incomplete set of portable ports")
        ports[str(phase)] = {file.stem: measure(file) for file in meshes}
    failures = [
        f"{phase}/{port}"
        for phase, parts in ports.items()
        for port, evidence in parts.items()
        if not evidence["pass"]
    ]
    result = {"pass": not failures, "failures": failures, "phases": ports}
    (args.output / "topology.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {"pass": not failures, "checked": sum(map(len, ports.values())), "failures": failures}
        )
    )
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
