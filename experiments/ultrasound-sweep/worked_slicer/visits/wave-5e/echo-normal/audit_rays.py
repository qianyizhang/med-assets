"""Check the actual local origins and target footprints against the pinned cage."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import NotRequired, TypedDict

import numpy as np
import point_cloud_utils as pcu


class Obstruction(TypedDict):
    index: int
    face: int
    cageMm: float
    targetDepthMm: float


class TargetGroup(TypedDict):
    clear: int
    targets: int
    blocked: int
    examples: list[list[float]]
    definiteObstructions: list[Obstruction]
    visibleSigns: NotRequired[dict[str, int]]
    witness: NotRequired[list[dict[str, object]]]


def mesh(path):
    raw = path.read_bytes()
    vertices, triangles = map(int, np.frombuffer(raw, dtype="<u4", count=2))
    points = np.frombuffer(raw, "<f4", vertices * 3, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, "<u4", triangles * 3, 8 + vertices * 12).reshape(-1, 3)
    return points, faces.astype(np.int32), hashlib.sha256(raw).hexdigest()


def audit(mesh_path, matrix, source):
    frame = matrix["body"]
    origin = np.array(frame["originMm"])
    axes = np.array(frame["axes"])
    bone, bf, bsha = mesh(mesh_path / "bones.mesh")
    cartilage, cf, csha = mesh(mesh_path / "cartilage.mesh")
    engine = pcu.RayMeshIntersector(np.vstack([bone, cartilage]), np.vstack([bf, cf + len(bone)]))
    result = {}
    for chapter, exemplar in source.items():
        groups: dict[str, TargetGroup] = {}
        for name, target in exemplar["targets"].items():
            contact = origin + np.array(target["origin"]) @ axes
            points = origin + np.array(target["points"]) @ axes
            rays = points - contact
            distances = np.linalg.norm(rays, axis=1)
            rays /= distances[:, None]
            indices, _, depth = engine.intersect_rays(
                np.ascontiguousarray(np.broadcast_to(contact, points.shape)),
                np.ascontiguousarray(rays),
                0.001,
            )
            hits = (indices >= 0) & (depth < distances - 0.05)
            blocked = np.flatnonzero(hits).tolist()
            clear = np.flatnonzero(~hits).tolist()
            groups[name] = {
                "clear": len(clear),
                "targets": len(points),
                "blocked": len(blocked),
                "examples": [target["points"][i] for i in clear[:4]],
                "definiteObstructions": [
                    {
                        "index": i,
                        "face": int(indices[i]),
                        "cageMm": float(depth[i]),
                        "targetDepthMm": float(distances[i]),
                    }
                    for i in blocked[:5]
                ],
            }
            if name == "color":
                cells = [exemplar["color"][i] for i in clear]
                groups[name]["visibleSigns"] = {
                    "toward": sum(cell["displayed"] > 0 for cell in cells),
                    "away": sum(cell["displayed"] < 0 for cell in cells),
                    "wrapped": sum(cell["displayed"] * cell["raw"] < 0 for cell in cells),
                }
                groups[name]["witness"] = [cells[i] for i in range(min(4, len(cells)))]
        result[chapter] = {"frame": exemplar["frame"], "phase": exemplar["phase"], "groups": groups}
        if "fac" in exemplar:
            result[chapter]["fac"] = [
                {key: row[key] for key in ("areaMm2", "base", "apex", "annulus")} if row else None
                for row in exemplar["fac"]
            ]
        if "ivc" in exemplar:
            result[chapter]["ivc"] = exemplar["ivc"]
        if "spectral" in exemplar:
            result[chapter]["spectral"] = [
                {key: val for key, val in row.items() if key not in {"origin", "points"}}
                for row in exemplar["spectral"]
            ]
    return {"cage": {"bones": bsha, "cartilage": csha}, "chapters": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("chest_fixture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(
        Path("models/cardiac_echo_chest/exports/r01"),
        json.loads(args.chest_fixture.read_text()),
        json.loads(args.source.read_text()),
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
