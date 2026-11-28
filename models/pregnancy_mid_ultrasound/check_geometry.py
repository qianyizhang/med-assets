"""Verify clean packed ports against the dense authored reference and saved planes."""

import argparse
import importlib.util
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import read_poses, validate_mesh
from geometry import VOXEL_MM
from PIL import Image, ImageDraw, ImageFont
from rebuild import PORTS
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
CAMPAIGN = ROOT / "records/campaigns/ultrasound-refinement"
# The calvarial band wraps the vault with bilateral orbital notches.
# The spine and femora intentionally contain separate solid components.
TOPOLOGY = {
    "fetus": (1, 2),
    "calvarium": (1, -2),
    "heart": (1, 2),
    "spine": (31, 62),
    "placenta": (1, 0),
    "femur": (2, 4),
}
PLANES = {
    "fetus": (("brain", 48), ("abdomen", 10)),
    "calvarium": (("brain", 20),),
    "heart": (("heart", 8),),
    "spine": (("spine-limbs", 10),),
    "placenta": (("placenta", 12), ("placenta", 48)),
    "femur": (("spine-limbs", 24),),
}
BASELINE = {
    "fetus": "brain",
    "calvarium": "brain",
    "heart": "heart",
    "spine": "spine-limbs",
    "placenta": "placenta",
    "femur": "spine-limbs",
}
DIRECTIONS = ("fieldToMesh", "meshToField")


def campaign_helper(wave):
    path = CAMPAIGN / wave / "measure.py"
    spec = importlib.util.spec_from_file_location(f"wave_{wave}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load comparison methods from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def packed(path):
    raw = path.read_bytes()
    validate_mesh(raw, path)
    vertices, faces = struct.unpack_from("<2I", raw)
    points = np.frombuffer(raw, "<f4", vertices * 3, 8).astype(float).reshape(-1, 3)
    indices = np.frombuffer(raw, "<u4", faces * 3, 8 + 12 * vertices).reshape(-1, 3)
    return points * VOXEL_MM, indices


def distances(geometry, reference, candidate):
    """Use 0.5 mm covering samples to bound the continuous 3D error."""
    samples = [geometry.samples(primitives) for primitives in (reference, candidate)]
    checks = {}
    for label, source, target in zip(DIRECTIONS, samples, reversed(samples), strict=True):
        d = cKDTree(target).query(source, workers=2)[0]
        worst = d.argmax()
        checks[label] = {
            "sampledP95UpperMm": float(np.percentile(d, 95)),
            "sampledMaxUpperMm": float(d[worst]),
            "continuousMaxUpperMm": float(d[worst] + 0.5),
            "worstSampleRasMm": source[worst].tolist(),
            "samples": len(source),
        }
    return checks


def component_volumes(geometry, points, faces):
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, components = geometry.connectivity(edges)
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.bincount(components[faces[:, 0]], weights=geometry.dot(a, np.cross(b, c)) / 6)


def draw_sections(name, geometry, source, original, candidate, baselines, output):
    """Render matched full cuts at the saved plane and two parallel offsets."""
    width, height = 310, 260
    ink = ("#ffc16e", "#a89abf", "#49e6db")
    image = Image.new("RGB", (3 * width, 76 + len(PLANES[name]) * height), "#19232c")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    draw.text((14, 12), f"Mid-trimester {name} · authored field cuts", fill="white", font=font)
    for index, label in enumerate(("Dense authored field", "Previous export", "Refined export")):
        x = 14 + 190 * index
        draw.line((x, 49, x + 22, 49), fill=ink[index], width=3)
        draw.text((x + 28, 39), label, fill="white", font=font)
    diagnostics = []
    for row, (route, frame) in enumerate(PLANES[name]):
        pose_file = baselines / f"pregnancy-mid-{route}/sweep.js"
        pose = read_poses(pose_file)[frame]
        basis = np.asarray([pose["width"], pose["beam"]])
        normal = np.cross(*basis)
        contact = np.asarray(pose["contact"]) * VOXEL_MM
        offsets = (-1.5, 0.0, 1.5)
        cuts = [
            [
                geometry.cut(triangles, contact + offset * normal, normal)
                for triangles in (source, original, candidate)
            ]
            for offset in offsets
        ]
        all_points = np.concatenate([c.reshape(-1, 3) for planes in cuts for c in planes])
        if not len(all_points):
            raise ValueError(f"{name}: {route} frame {frame} has no reference plane overlap")
        local = np.einsum("vi,ji->vj", all_points - contact, basis)
        center = (local.min(axis=0) + local.max(axis=0)) / 2
        zoom = min(
            (width - 30) / max(10, np.ptp(local[:, 0])),
            (height - 54) / max(10, np.ptp(local[:, 1])),
        )
        for col, (offset, planes) in enumerate(zip(offsets, cuts, strict=True)):
            x, y = col * width, 76 + row * height
            draw.text(
                (x + 14, y), f"{route} · frame {frame} · {offset:+g} mm", fill="#dbe8ef", font=font
            )
            for color, segments in zip(ink, planes, strict=True):
                mapped = (np.einsum("svi,ji->svj", segments - contact, basis) - center) * zoom
                mapped += (x + width / 2, y + height / 2 + 14)
                for a, b in mapped:
                    draw.line((*a, *b), fill=color, width=2)
            field, _, refined = planes
            result = (
                dict(
                    zip(
                        DIRECTIONS,
                        (geometry.compare(field, refined), geometry.compare(refined, field)),
                        strict=True,
                    )
                )
                if len(field) and len(refined)
                else {}
            )
            diagnostics.append(
                dict(
                    route=route,
                    frame=frame,
                    offsetMm=offset,
                    fieldSegments=len(field),
                    meshSegments=len(refined),
                    distances=result,
                )
            )
    image.save(output / f"{name}-field-cuts.webp", quality=89)
    return diagnostics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, help="Fresh output from rebuild.py --reference")
    parser.add_argument(
        "baseline", type=Path, help="Baseline sweeps directory with packed meshes and sweep.js"
    )
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", choices=PORTS, action="append")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    geometry, turns = (campaign_helper(wave) for wave in ("wave-1", "wave-1b"))
    results = {}
    all_passed = True
    for name in args.only or PORTS:
        path = args.replay / f"{name}.mesh"
        baseline = args.baseline / f"pregnancy-mid-{BASELINE[name]}/scenes/{name}.mesh"
        rv, rf = packed(baseline)
        with np.load(args.replay / f"{name}-field.npz", allow_pickle=False) as reference:
            source_points, source_faces = reference["vertices"], reference["faces"]
        points, faces = packed(path)
        dense, candidate = source_points[source_faces], points[faces]
        topology = geometry.topology(points, faces)
        components, euler = TOPOLOGY[name]
        shell_volumes = component_volumes(geometry, points, faces)
        topology_ok = (
            topology["components"] == components
            and topology["euler"] == euler
            and (shell_volumes > 0).all()
            and not any(
                topology[key]
                for key in (
                    "openEdges",
                    "nonmanifoldEdges",
                    "misorientedSharedEdges",
                    "degenerateTriangles",
                    "intersectingNonincidentPairs",
                )
            )
        )
        turning = turns.silhouette(dense, candidate, 3)
        distance = distances(geometry, dense, candidate)
        volume = component_volumes(geometry, source_points, source_faces).sum()
        volume_delta = float((topology["signedVolumeMm3"] / volume - 1) * 100)
        bounds = float(
            np.max(
                np.abs(
                    np.array([points.min(axis=0), points.max(axis=0)])
                    - np.array([source_points.min(axis=0), source_points.max(axis=0)])
                )
            )
        )
        gates = {
            "closedOutwardTopology": bool(topology_ok),
            "triangles1500To8000": 1500 <= len(faces) <= 8000,
            "maxContinuousDistanceAtMost1_5Mm": all(
                d["continuousMaxUpperMm"] <= 1.5 for d in distance.values()
            ),
            "turningSilhouetteAtMost1Px": turning["maximumDeparturePx"] <= 1.0,
            "boundsAtMost1_5Mm": bounds <= 1.5,
            "volumeDeltaAtMost3Percent": abs(volume_delta) <= 3,
        }
        all_passed &= all(gates.values())
        raw = path.read_bytes()
        results[name] = dict(
            mesh={"sha256": sha256(raw).hexdigest(), "bytes": len(raw), "triangles": len(faces)},
            baseline=geometry.identity(baseline) | {"triangles": len(rf)},
            topology=topology,
            turningSilhouette=turning,
            bidirectionalSurfaceDistance=distance,
            volumeDeltaPercent=volume_delta,
            boundsErrorMm=bounds,
            savedPlaneDiagnostics=draw_sections(
                name, geometry, dense, rv[rf], candidate, args.baseline, args.output
            ),
            gates=gates,
        )
        print(name, gates, flush=True)
    (args.output / "geometry.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
