"""Verify loaded valve shells, frozen cuts, and signed motion independently."""

import argparse
import json
from pathlib import Path

import numpy as np
import pymeshlab
from scipy.ndimage import distance_transform_edt, label
from skimage.draw import polygon
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from trimesh.proximity import closest_point_naive
from trimesh.util import concatenate
from verify_mesh_slicer import contour_error

LIMIT = 0.5
SEMILUNAR = ("aortic-cusp", "pulmonary-cusp", "as-aortic-cusp")
SHEET_GROUPS = ("mitral-sheet", "tricuspid-sheet", *SEMILUNAR)
EJECTION = ("0.18", "0.2")
CUTS = (
    ("PSAX AV", "psax-av", "0.2", "AV"),
    ("PLAX AV matched ejection", "plax", "0.2", "AV"),
    ("PLAX AV saved ES", "plax", "0.35", "AV"),
    ("A5C AV", "a5c", "0.35", "AV"),
    ("A4C MV filling", "a4c", "0.52", "MV"),
    ("A4C TV filling", "a4c", "0.52", "TV"),
    ("PSAX MV", "psax-mv", "0.35", "MV"),
    ("RV inflow", "rv-inflow", "0.52", "TV"),
    ("RV outflow", "rv-outflow", "0.2", "PV"),
    ("Subcostal RVOT", "subcostal-sax", "0.2", "PV"),
)


def packed(path):
    with path.open("rb") as data:
        vertices, triangles = np.fromfile(data, dtype="<u4", count=2)
        xyz = np.fromfile(data, dtype="<f4", count=3 * vertices).reshape(-1, 3)
        indices = np.fromfile(data, dtype="<u4", count=3 * triangles).reshape(-1, 3)
        if data.read(1):
            raise ValueError(f"Unexpected trailing mesh bytes: {path}")
    return xyz, indices


def topology(body):
    model = pymeshlab.MeshSet()
    model.add_mesh(pymeshlab.Mesh(body.vertices, body.faces.astype(np.int32)))
    model.compute_selection_by_self_intersections_per_face()
    inter = int(model.current_mesh().face_selection_array().sum())
    return {
        "watertight": bool(body.is_watertight),
        "winding": bool(body.is_winding_consistent),
        "nondegenerate": bool(np.min(body.area_faces) > 1e-9),
        "selfIntersectionFaces": inter,
    }


def numerical_pass(value):
    return all(
        (
            value["watertight"],
            value["winding"],
            value["nondegenerate"],
            value["selfIntersectionFaces"] == 0,
        )
    )


def body_for(part, indices):
    return Trimesh(np.asarray(part["positions"]).reshape(-1, 3), indices, process=False)


def open_sheet(rows):
    points = np.asarray(rows)
    r, c = points.shape[:2]
    faces = []
    for i in range(r - 1):
        for j in range(c - 1):
            a = i * c + j
            faces.extend(((a, a + 1, a + c + 1), (a, a + c + 1, a + c)))
    return Trimesh(points.reshape(-1, 3), faces, process=False)


def section(body, plane):
    origin = np.asarray(plane["origin"])
    hits = mesh_plane(body, plane["normal"], origin)
    return (hits - origin) @ np.asarray([plane["right"], plane["down"]]).T


def points_in_cut(segments):
    if len(segments) == 0:
        return np.empty((0, 2), dtype=float)
    count = np.maximum(1, np.ceil(np.linalg.norm(segments[:, 0] - segments[:, 1], axis=1) / 0.05))
    return np.concatenate(
        [np.linspace(a, b, int(n) + 1) for (a, b), n in zip(segments, count, strict=True)]
    )


def compare_cut(reference, body, plane):
    expected = points_in_cut(section(reference, plane))
    candidate = points_in_cut(section(body, plane))
    if not len(expected) and not len(candidate):
        return {"neverInPlane": True, "pass": True}
    if not len(expected) or not len(candidate):
        # Finite thickness creates a real cut even when the fitted midpage
        # sits just next to the nominal plane. Report it separately.
        tissue = reference if len(candidate) else body
        distance = abs((tissue.vertices - plane["origin"]) @ np.asarray(plane["normal"]))
        return {
            "thicknessOnlyClosestMm": float(distance.min()),
            "pass": bool(distance.min() <= LIMIT),
        }
    return contour_error(expected, candidate, LIMIT)


def minimum_segment_distance(points, polyline):
    ring = np.asarray(polyline)
    next_points = np.roll(ring, -1, axis=0)
    start = points[:, None, :] - ring
    chord = next_points - ring
    rel = np.clip(np.einsum("ijk,jk->ij", start, chord) / (chord**2).sum(axis=1), 0, 1)
    return np.linalg.norm(start - rel[..., None] * chord, axis=2).min(axis=1)


def tip_error(part, packed_body):
    tip_pairs = np.asarray(part["midpagePairs"][-1])
    paired = packed_body.vertices[tip_pairs].mean(axis=1)
    expected = np.asarray(part["tips"])
    return float(np.linalg.norm(paired - expected, axis=1).max())


def witness_projected_aperture(parts, ext, axis_basis, radius=10.50, step=0.05):
    # Orthogonal geometric aperture after occluding the physical cusp and
    # deposit triangles. Count the main central blood component, not radial seams.
    columns = int(2 * ext / step) + 1
    center = (columns - 1) / 2
    rows, cols = np.indices((columns, columns))
    disk = ((rows - center) * step) ** 2 + ((cols - center) * step) ** 2 <= radius**2
    for body, location in parts:
        for tri in (body.triangles - location) @ axis_basis:
            pixel = center + tri / step
            rr, cc = polygon(pixel[:, 1], pixel[:, 0], disk.shape)
            disk[rr, cc] = False
    comps, _ = label(disk)
    bincount = np.bincount(comps.flat)
    bincount[0] = 0
    largest = int(bincount.max(initial=0))
    projected_center = int(comps[int(center), int(center)])
    return {
        "areaMm2": largest * step**2,
        "pitchMm": step,
        "openSamples": largest,
        "componentAtProjectedHingeCenterMm2": int(bincount[projected_center]) * step**2,
        "largestInscribedClearRadiusMm": float(distance_transform_edt(disk).max() * step),
    }


def source_visibility(cuts, materials, plane):
    # Shape witness only; measured section tissue supports the separate
    # grayscale witness in verify_flow.py. Keep every actual tissue crossing.
    return {
        name: round(float(np.linalg.norm(hits[:, 0] - hits[:, 1], axis=1).sum()), 5)
        for name, body in materials.items()
        if len(hits := section(body, plane)) and (name.startswith("as-calcific") or name in cuts)
    }


def native_contact(state, id, mesh_names, cuff):
    hinge = np.asarray(state["parts"][id]["hinge"])
    near = []
    for name in mesh_names:
        packed_body = state["loaded"][name]
        points = np.asarray(packed_body["positions"]).reshape(-1, 3)
        faces = np.asarray(packed_body["indices"]).reshape(-1, 3)
        surface = Trimesh(points, faces[: packed_body["lateralTriangleCount"]], process=False)
        near.append(closest_point_naive(surface, hinge)[1])
    distances = np.min(near, axis=0)
    return {
        "maxHingeCenterToLateralWallMm": float(distances.max()),
        "cuffRadiusMm": cuff,
        "minimumContactPenetrationMm": float(cuff - distances.max()),
    }


def validate(fixture, exported):
    templates = {path.stem: packed(path) for path in sorted(exported.glob("*.mesh"))}
    assert len(templates) == len(fixture["claims"]) == 20
    doc = {
        "pass": True,
        "limitMm": LIMIT,
        "phases": {},
        "cuts": {},
        "apertures": {},
        "calcificSections": {},
    }
    source_roles = {
        "AV": "aortic-cusp",
        "PV": "pulmonary-cusp",
        "MV": "mitral-sheet",
        "TV": "tricuspid-sheet",
    }
    root = fixture["aorticRoot"]
    projection = np.column_stack((root["across"], root["span"]))
    for phase, state in fixture["states"].items():
        parts = state["parts"]
        meshes = {name: body_for(part, templates[name][1]) for name, part in parts.items()}
        formal = {name: topology(body) for name, body in meshes.items()}
        assert all(map(numerical_pass, formal.values())), {
            id: row for id, row in formal.items() if not numerical_pass(row)
        }
        groups = {
            prefix: topology(
                concatenate([body for id, body in meshes.items() if id.startswith(prefix)])
            )["selfIntersectionFaces"]
            for prefix in SHEET_GROUPS
        }
        assert all(value == 0 for value in groups.values()), (phase, groups)
        hinge_fit = {}
        for leaflet, group in [
            (id, next(group for group in SHEET_GROUPS if id.startswith(group)))
            for id in parts
            if "midpagePairs" in parts[id]
        ]:
            annulus = {
                "mitral": "mitral",
                "tricuspid": "tricuspid",
                "aortic": "aortic",
                "pulmonary": "pulmonary",
                "as": "aortic",
            }[group.split("-")[0]]
            errors = minimum_segment_distance(
                np.asarray(parts[leaflet]["hinge"]), parts[annulus + "-hinge"]["hinge"]
            )
            hinge_fit[leaflet] = {
                "maxMm": float(errors.max()),
                "p95Mm": float(np.percentile(errors, 95)),
            }
            assert errors.max() <= LIMIT, (phase, leaflet, errors.max())
        endpoints = {
            name: tip_error(part, meshes[name])
            for name, part in parts.items()
            if "midpagePairs" in part
        }
        assert max(endpoints.values()) < 1e-4
        cuff = (
            {
                name: native_contact(state, name, vessels, radius)
                for name, vessels, radius in [
                    ("aortic-hinge", ("lvot-lumen", "aorta-lumen"), 0.52),
                    ("pulmonary-hinge", ("rvot-lumen", "pulmonary-artery-lumen"), 0.74),
                ]
            }
            if state["loaded"]
            else {}
        )
        assert all(row["minimumContactPenetrationMm"] >= 0 for row in cuff.values()), (phase, cuff)
        doc["phases"][phase] = {
            "parts": formal,
            "interleafletIntersectionFaces": groups,
            "hingeToLeaflet": hinge_fit,
            "tipMaxErrorMm": endpoints,
            "nativeCuffContact": cuff,
        }
        if phase in ("0", "0.35", *EJECTION):
            out = {}
            for variant, prefix in [("normal", "aortic-cusp"), ("restricted", "as-")]:
                walls = [
                    (body, root["center"]) for id, body in meshes.items() if id.startswith(prefix)
                ]
                out[variant] = witness_projected_aperture(walls, 11, projection)
            doc["apertures"][phase] = out
        for label_name, view, exact, source in CUTS:
            if phase != exact:
                continue
            plane = fixture["planes"][view]
            prefix = source_roles[source]
            selected = {id: part for id, part in parts.items() if id.startswith(prefix)}
            if source == "AV":
                selected.update(
                    {id: part for id, part in parts.items() if id.startswith("as-aortic")}
                )
            doc["cuts"][label_name] = {
                name: compare_cut(open_sheet(part["midpage"]), meshes[name], plane)
                for name, part in selected.items()
            }
            if source == "AV":
                doc["calcificSections"][label_name] = source_visibility(selected, meshes, plane)
        for name, (static_xyz, _) in templates.items():
            if phase == str(fixture["claims"][name]["referencePhase"]):
                assert np.array_equal(static_xyz, meshes[name].vertices), (phase, name)
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("exports", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())
    document = validate(fixture, args.exports)
    document["pass"] = all(
        row["pass"] for cuts in document["cuts"].values() for row in cuts.values()
    )
    for phase in EJECTION:
        normal, restricted = document["apertures"][phase].values()
        assert normal["areaMm2"] > 3 * restricted["areaMm2"] > 0
    args.output.write_text(json.dumps(document, indent=2) + "\n")
    if not document["pass"]:
        print(
            [
                (label_name, key, r)
                for label_name, cuts in document["cuts"].items()
                for key, r in cuts.items()
                if not r["pass"]
            ]
        )
        raise SystemExit("At least one saved cut exceeds the 0.5 mm guide")


if __name__ == "__main__":
    main()
