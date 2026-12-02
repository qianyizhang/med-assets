"""Reduce a decoded authored torso with fixed probe seats and truncation rims."""

import argparse
import itertools
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from scipy.spatial import cKDTree


def area_vectors(vertices, faces):
    triangles = vertices[faces]
    return np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])


def collapse_pass(vertices, faces, locked, wanted, maximum_edge, minimum_dot):
    incident = defaultdict(set)
    neighbors = defaultdict(set)
    for i, (a, b, c) in enumerate(faces.tolist()):
        incident[a].add(i)
        incident[b].add(i)
        incident[c].add(i)
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    edges = np.asarray(
        [
            (a, b)
            for a in sorted(neighbors)
            for b in sorted(neighbors[a])
            if a < b and not (locked[a] or locked[b])
        ]
    )
    if not len(edges):
        return faces, 0
    lengths = np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1)
    originals = area_vectors(vertices, faces)
    lengths_original = np.linalg.norm(originals, axis=1)
    mapping = np.arange(len(vertices))
    used = set()
    collapsed = 0
    for edge_idx in np.argsort(lengths, kind="stable"):
        if lengths[edge_idx] > maximum_edge:
            break
        a, b = map(int, edges[edge_idx])
        if a in used or b in used:
            continue
        joined = incident[a] & incident[b]
        if len(joined) != 2 or (neighbors[a] & neighbors[b]) != (
            set(faces[list(joined)].flat) - {a, b}
        ):
            continue
        for keep, remove in ((a, b), (b, a)):
            remaining = np.array(sorted(incident[remove] - joined))
            before = faces[remaining]
            after = area_vectors(vertices, np.where(before == remove, keep, before))
            after_length = np.linalg.norm(after, axis=1)
            if np.any(after_length < 1e-12):
                continue
            projected = np.einsum("ij,ij->i", originals[remaining], after)
            if np.any(projected < minimum_dot * lengths_original[remaining] * after_length):
                continue
            mapping[remove] = keep
            used.update(neighbors[a] | neighbors[b] | {a, b})
            collapsed += 1
            break
        if collapsed == wanted:
            break
    result = mapping[faces]
    a, b, c = result.T
    result = result[(a != b) & (a != c) & (b != c)]
    assert len(result) == len(faces) - 2 * collapsed
    return result, collapsed


def protect_truncation(vertices, faces, caps_mm, scale, tolerance_mm):
    """Keep both cap-to-side seams and their adjoining triangles exact."""
    locked = np.zeros(len(vertices), dtype=bool)
    summary = []
    for z in caps_mm:
        in_plane = np.abs(vertices[:, 2] * scale - z) <= tolerance_mm
        cap = in_plane[faces].all(axis=1)
        side = np.unique(faces[~cap])
        seam = np.unique(faces[cap])
        seam = seam[np.isin(seam, side, assume_unique=True)]
        assert len(seam) > 0 and np.all(in_plane[seam])
        touching = np.isin(faces, seam).any(axis=1)
        locked[np.unique(faces[touching])] = True
        summary.append(
            {
                "zMm": z,
                "capTriangles": int(cap.sum()),
                "seamVertices": len(seam),
                "exactSeamIncidentTriangles": int(touching.sum()),
            }
        )
    return locked, summary


def reduce(stock, centers, controls, scale):
    vertices, faces = decode_mesh(stock, "exact stock")
    # Coincident extraction positions account for the zero-area cells.
    vertices, inverse = np.unique(vertices, axis=0, return_inverse=True)
    faces = inverse[faces]
    faces = faces[np.linalg.norm(area_vectors(vertices, faces), axis=1) > 0]
    locked, caps = protect_truncation(
        vertices, faces, controls["strictCapPlanesMm"], scale, controls["capCoplanarToleranceMm"]
    )
    fixed_cap_faces = faces[locked[faces].all(axis=1)]
    locked |= (
        cKDTree(np.asarray(centers)).query(vertices)[0] * scale <= controls["keepWithinContactMm"]
    )
    for axis, operation in itertools.product(range(3), (np.argmin, np.argmax)):
        locked[operation(vertices[:, axis])] = True
    protected_faces = faces[locked[faces].all(axis=1)]
    starting_faces = len(faces)
    steps = []
    target = controls["targetTriangles"]
    normal_dot = np.cos(np.deg2rad(controls["maximumNormalTurnPerCollapseDeg"]))
    points = vertices.astype(float)
    for _ in range(controls["maximumPasses"]):
        if len(faces) <= target:
            break
        faces, count = collapse_pass(
            points,
            faces,
            locked,
            (len(faces) - target) // 2,
            controls["maximumEdgeMm"] / scale,
            normal_dot,
        )
        steps.append(count)
        if not count:
            break

    def oriented(face):
        return tuple(np.roll(face, -np.argmin(face)))

    represented = {oriented(face) for face in faces}
    assert all(oriented(face) in represented for face in protected_faces)
    used, remapped = np.unique(faces, return_inverse=True)
    result = mesh_bytes(vertices[used], remapped.reshape(-1, 3))
    return result, {
        "body": identity(result),
        "triangles": len(faces),
        "vertices": len(used),
        "afterExactCoincidentWeldTriangles": starting_faces,
        "caps": caps,
        "retainedAllCapPerimeterFaces": len(fixed_cap_faces),
        "retainedProtectedFaces": len(protected_faces),
        "lockedVertices": int(locked.sum()),
        "collapsesByPass": steps,
        "allVerticesFromStock": True,
        "stock": identity(stock),
    }


REPO = Path(__file__).resolve().parents[4]


def identity(payload):
    return {"sha256": sha256(payload).hexdigest(), "bytes": len(payload)}


def from_authored_fields(group, expected, route_pins):
    if group == "early-first":
        import build_early_pregnancy as early
        import build_pregnancy as first

        early_mesh = early.mesh_for("torso")
        first_mesh = first.anatomy.mesh_for("torso")
        source = mesh_bytes(*early_mesh)
        if source != mesh_bytes(*first_mesh):
            raise ValueError("Early and first-trimester source torso bytes differ")
        routes = [
            (track, builder, mesh)
            for tracks, builder, mesh in (
                (early.read_tracks(), early, early_mesh),
                (first.read_pregnancy_tracks(), first, first_mesh),
            )
            for track in tracks
        ]
    else:
        import build_gestational as late

        model = late.Gestation("late")
        torso = model.mesh("torso")
        source = mesh_bytes(*torso)
        routes = [
            (track, late, torso)
            for track in late.read_tracks()
            if track["pregnancyStage"] == "late"
        ]
    if identity(source) != expected:
        raise ValueError(f"Authored {group} torso source differs from the frozen extraction")
    contacts = []
    for track, builder, mesh in routes:
        route = track["id"]
        if route not in route_pins:
            raise ValueError(f"Unexpected torso replay route {route}")
        if group == "late":
            poses, _, _ = builder.poses(track, model, mesh)
        else:
            poses, _ = builder.poses(track, mesh)
        packed = ("const sweep = " + json.dumps(poses, separators=(",", ":")) + ";\n").encode()
        if identity(packed) != route_pins[route]:
            raise ValueError(f"Authored torso replay pose differs for {route}")
        contacts.extend(frame["contact"] for frame in poses)
    return source, contacts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory for torso.mesh")
    parser.add_argument("--inputs", required=True, type=Path, help="The owner revision inputs.json")
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_bytes())
    for path, expected in inputs["sources"].items():
        if identity((REPO / path).read_bytes()) != expected:
            raise ValueError(f"Authored torso source file changed: {path}")
    stock, contacts = from_authored_fields(inputs["bodyGroup"], inputs["stock"], inputs["poses"])
    candidate, result = reduce(stock, contacts, inputs["reduction"], inputs["mmPerSceneUnit"])
    observed = result["body"] | {"triangles": result["triangles"]}
    if observed != inputs["output"]:
        raise ValueError(f"Exact authored torso reduction differs: {observed}")
    args.output.mkdir(parents=True)
    (args.output / "torso.mesh").write_bytes(candidate)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
