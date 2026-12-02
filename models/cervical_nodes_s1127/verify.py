"""Verify exact bilateral nodes, dense-reference cuts and native neck clearances."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import point_cloud_utils as pcu
import trimesh
from build_study import volume
from delivery import decode_mesh
from rebuild import OWNER, REPO, read_placement
from scipy.spatial import cKDTree

SECTION_LIMIT_MM = 0.5
SILHOUETTE_LIMIT_PX = 1.0
TEACHING_ZOOM_PX_PER_MM = 3.0
NECK_MESH_ASSETS = {
    "anatomy:s1127:thyroid",
    "anatomy:s1127:trachea",
    "anatomy:s1127:carotid-left",
    "anatomy:s1127:carotid-right",
    "anatomy:s1127:internal-jugular-right",
}


def methods(wave):
    path = REPO / f"records/campaigns/ultrasound-refinement/{wave}/measure.py"
    spec = importlib.util.spec_from_file_location(f"measure_{wave}", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mesh(path, scale, digest=None):
    raw = path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    if digest is not None and sha256 != digest:
        raise ValueError(f"Changed packed mesh identity: {path}")
    points, indices = decode_mesh(raw, path)
    return (points.astype(float) * scale, indices.astype(np.int32)), {
        "sha256": sha256,
        "bytes": len(raw),
        "triangles": len(indices),
    }


def closest_signed(points, surface):
    vertices, faces = [np.ascontiguousarray(a) for a in surface]
    return pcu.signed_distance_to_mesh(np.ascontiguousarray(points), vertices, faces)[0]


def samples(surface):
    vertices, faces = surface
    triangles = vertices[faces]
    edge_midpoints = ((triangles + np.roll(triangles, 1, axis=1)) / 2).reshape(-1, 3)
    return np.vstack((vertices, triangles.mean(axis=1), edge_midpoints))


def compare_ports(first, second, geometry, turn, config):
    scale = config["millimetresPerUnit"]
    receipts, exports, references = {}, {}, {}
    for side in config["sides"]:
        for role, target in config["triangleTargets"].items():
            name = f"{side}-{role}"
            filename = f"{name}.mesh"
            export, pin = mesh(first / filename, scale)
            _, repeat = mesh(second / filename, scale, pin["sha256"])
            _, package = mesh(OWNER / "exports" / "r01" / filename, scale, pin["sha256"])
            dense, dense_pin = mesh(first / "references" / filename, scale)
            mesh(second / "references" / filename, scale, dense_pin["sha256"])
            if pin != repeat or pin != package or pin["triangles"] != target or target > 2000:
                raise ValueError(f"Exact export/economy gate failed: {name}")
            points, faces = export
            topology = geometry.topology(points, faces)
            decoded = trimesh.Trimesh(points, faces, process=False)
            closed = (
                topology["components"] == 1
                and topology["euler"] == 2
                and topology["signedVolumeMm3"] > 0
                and decoded.is_volume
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
            if not closed:
                raise ValueError(f"Expected one closed outward shell: {name}: {topology}")
            outline = turn.silhouette(dense[0][dense[1]], points[faces], TEACHING_ZOOM_PX_PER_MM)
            if outline["maximumDeparturePx"] > SILHOUETTE_LIMIT_PX:
                raise ValueError(f"Teaching-zoom silhouette drift: {name}: {outline}")
            voxel_z = points[:, 2] / scale
            level = config["levelRegistration"]["protectedShellZVoxel"]
            if voxel_z.min() < level[0] or voxel_z.max() > level[1]:
                raise ValueError(f"{name}: shell leaves the reviewed level III interval")
            dense_to_port = np.abs(closest_signed(samples(dense), export))
            port_to_dense = np.abs(closest_signed(samples(export), dense))
            record = {
                **pin,
                "denseReference": dense_pin,
                "topology": topology,
                "turningSilhouette": outline,
                "zBoundsVoxel": [float(voxel_z.min()), float(voxel_z.max())],
                "sampledDenseToPortP95Mm": float(np.percentile(dense_to_port, 95)),
                "sampledPortToDenseP95Mm": float(np.percentile(port_to_dense, 95)),
                "sampledDenseToPortMaxMm": float(dense_to_port.max()),
                "sampledPortToDenseMaxMm": float(port_to_dense.max()),
                "purpose": "closed acoustic envelope of the node"
                if role == "cortex"
                else "one contained bright hilar echo volume",
            }
            if role == "cortex":
                donor, donor_pin = mesh(first / "references" / f"{side}-hra-capsule.mesh", scale)
                mesh(second / "references" / f"{side}-hra-capsule.mesh", scale, donor_pin["sha256"])
                record["sampledHraCapsuleToPortMaxMm"] = float(
                    np.abs(closest_signed(samples(donor), export)).max()
                )
            receipts[name], exports[name], references[name] = record, export, dense
    return receipts, exports, references


def surface_contacts(a, b, geometry):
    """Separate crossing counts from pre-existing within-surface intersections."""
    av, af = a
    bv, bf = b
    triangles = bv[bf]
    relevant = (
        (triangles.max(axis=1) >= av.min(axis=0)) & (triangles.min(axis=1) <= av.max(axis=0))
    ).all(axis=1)
    relevant_faces = bf[relevant]
    if not len(relevant_faces):
        return 0
    crossings = geometry.self_intersections(
        np.vstack((av, bv)), np.vstack((af, relevant_faces + len(av)))
    )
    return (
        crossings
        - geometry.self_intersections(av, af)
        - geometry.self_intersections(bv, relevant_faces)
    )


def nesting(meshes, geometry):
    result = {}
    for side in ("left", "right"):
        cortex = meshes[f"{side}-cortex"]
        hilum = meshes[f"{side}-fatty-hilum"]
        signed = closest_signed(samples(hilum), cortex)
        contacts = surface_contacts(hilum, cortex, geometry)
        if signed.max() >= 0 or contacts:
            raise ValueError(f"{side} fatty hilum breaches close cortex envelope")
        result[side] = {
            "minimumSampledInteriorClearanceMm": float(-signed.max()),
            "surfaceContacts": contacts,
        }
    return result


def clearance(export, config, geometry, case, frozen, left_ijv, left_digest):
    scale = config["millimetresPerUnit"]
    grid = frozen["coordinateSystem"]
    context = {}
    for item in frozen["meshes"]:
        if item["asset"] in NECK_MESH_ASSETS:
            context[item["asset"]] = mesh(REPO / item["path"], scale, item["sha256"])[0]
    context["anatomy:s1127:internal-jugular-left"], left_pin = mesh(left_ijv, scale, left_digest)
    bones = {}
    for name in ("clavicula_left", "clavicula_right", "sternum"):
        path = f"segmentations/{name}.nii.gz"
        occupied = volume(
            case / path,
            frozen["volumes"][path],
            "u1",
            tuple(grid["shape"]),
            np.asarray(grid["rasMmFromVoxel"]),
        )
        for chapter in ("thyroid-node", "thyroid-node-left"):
            pose = config["chapters"][chapter]
            ray = np.linspace(pose["contact"], pose["targetVoxel"], 401)
            voxels = tuple(np.rint(ray).astype(int).T)
            if occupied[voxels].any():
                raise ValueError(f"{chapter}: {name} interrupts the center beam")
        bones[name] = cKDTree(np.argwhere(occupied) * scale)

    results = {"leftJugularPin": left_pin, "centerBeamsClearOfBone": True, "nodes": {}}
    for side in ("left", "right"):
        node = export[f"{side}-cortex"]
        surface_samples = samples(node)
        by_shape = results["nodes"][side] = {}
        for aid, specimen in context.items():
            distances = closest_signed(surface_samples, specimen)
            crossings = surface_contacts(node, specimen, geometry)
            if crossings or distances.min() <= 0:
                raise ValueError(f"{side} node intersects {aid}")
            by_shape[aid] = {
                "minimumSampledSurfaceMm": float(distances.min()),
                "surfaceContacts": crossings,
            }
        for name, tree in bones.items():
            distances = tree.query(surface_samples)[0] - scale * np.sqrt(3) / 2
            if distances.min() <= 0:
                raise ValueError(f"{side} node enters CT {name} voxel envelope")
            by_shape[name] = {"conservativeSampledVoxelClearanceMm": float(distances.min())}
    return results


def chord(segments, lateral):
    x1, x2 = segments[:, :, 0].T - lateral
    crosses = (x1 < 0) != (x2 < 0)
    a, b = segments[crosses].transpose(1, 0, 2)
    depth = a[:, 1] + (lateral - a[:, 0]) * (b[:, 1] - a[:, 1]) / (b[:, 0] - a[:, 0])
    return np.sort(depth)


def plane_segments(surface, origin, normal):
    points, faces = surface
    decoded = trimesh.Trimesh(points, faces, process=False)
    # Dense reconstruction grid layers can lie exactly in the saved plane.
    # Trimesh handles coincident edges without emitting zero-length segments.
    return trimesh.intersections.mesh_plane(decoded, normal, origin)


def check_closed_section(segments, geometry):
    points, inverse = np.unique(segments.reshape(-1, 3).round(7), axis=0, return_inverse=True)
    edges = inverse.reshape(-1, 2)
    degrees = np.bincount(inverse, minlength=len(points))
    if not np.all(degrees == 2) or geometry.connectivity(edges)[0] != 1:
        raise ValueError("Expected one closed section loop")


def sections(config, exports, reference, geometry):
    result = {}
    for name, frame in config["chapters"].items():
        origin = np.asarray(frame["contact"]) * config["millimetresPerUnit"]
        axes = np.asarray([frame["width"], frame["beam"]])
        normal = np.cross(*axes)
        readings = result[name] = {"parts": {}, "excludedOutsideFieldParts": []}
        for part, candidate in exports.items():
            actual = plane_segments(candidate, origin, normal)
            expected = plane_segments(reference[part], origin, normal)
            measured = (actual - origin) @ axes.T
            measured_reference = (expected - origin) @ axes.T
            lower = np.array([-frame["fieldWidthMm"] / 2, 0])
            upper = np.array([frame["fieldWidthMm"] / 2, frame["fieldDepthMm"]])

            if part not in frame["expectedSectionParts"]:
                for section in (measured, measured_reference):
                    if len(section) and not (
                        np.any(section.max(axis=(0, 1)) < lower)
                        or np.any(section.min(axis=(0, 1)) > upper)
                    ):
                        raise ValueError(f"{name}: unexpected in-field section for {part}")
                if len(measured) or len(measured_reference):
                    readings["excludedOutsideFieldParts"].append(part)
                continue
            for section in (measured, measured_reference):
                if not len(section) or (section < lower).any() or (section > upper).any():
                    raise ValueError(f"{name}: frame misses or clips the {part} teaching section")
            check_closed_section(actual, geometry)
            check_closed_section(expected, geometry)
            comparisons = {
                direction: geometry.compare(a, b)
                for direction, a, b in (
                    ("denseToExport", expected, actual),
                    ("exportToDense", actual, expected),
                )
            }
            by_part = readings["parts"][part] = {
                direction + key[0].upper() + key[1:]: values[key]
                for direction, values in comparisons.items()
                for key in ("p95Mm", "maxMm")
            }
            if max(by_part.values()) > SECTION_LIMIT_MM:
                raise ValueError(f"{name}: dense authored section drift: {part}: {by_part}")
            if frame.get("caliper", {}).get("part") == part:
                lateral = frame["caliper"]["lateralMm"]
                candidate_chord = chord(measured, lateral)
                reference_chord = chord((expected - origin) @ axes.T, lateral)
                if len(candidate_chord) != 2 or len(reference_chord) != 2:
                    raise ValueError("Expected two right-cortex depth-chord endpoints")
                endpoint_delta = abs(reference_chord - candidate_chord)
                diameter_delta = abs(np.diff(reference_chord) - np.diff(candidate_chord))[0]
                readings["caliper"] = {
                    "lateralMm": lateral,
                    "depthMm": candidate_chord.tolist(),
                    "referenceDepthMm": reference_chord.tolist(),
                    "endpointDeltaMm": endpoint_delta.tolist(),
                    "diameterMm": float(np.diff(candidate_chord)[0]),
                    "diameterDeltaMm": float(diameter_delta),
                }
                if max(*endpoint_delta, diameter_delta) > SECTION_LIMIT_MM:
                    raise ValueError(f"Right-cortex caliper drift: {readings['caliper']}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--frozen", required=True, type=Path, help="Trial coordinate/source pins")
    parser.add_argument("--first", required=True, type=Path)
    parser.add_argument("--second", required=True, type=Path)
    parser.add_argument("--left-ijv", required=True, type=Path)
    parser.add_argument("--left-ijv-sha256", required=True)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    config = read_placement()
    frozen = json.loads(args.frozen.read_text())
    geometry, turn = methods("wave-1"), methods("wave-1b")
    ports, exports, references = compare_ports(args.first, args.second, geometry, turn, config)
    report = {
        "testedBase": frozen["base"],
        "allFourPackagedPortsMatchTwoCleanReplays": True,
        "ports": ports,
        "totalBytes": sum(p["bytes"] for p in ports.values()),
        "totalTriangles": sum(p["triangles"] for p in ports.values()),
        "sections": sections(config, exports, references, geometry),
        "nesting": nesting(exports, geometry),
        "denseReferenceNesting": nesting(references, geometry),
        "clearance": clearance(
            exports,
            config,
            geometry,
            args.case,
            frozen,
            args.left_ijv,
            args.left_ijv_sha256,
        ),
    }
    args.report.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
