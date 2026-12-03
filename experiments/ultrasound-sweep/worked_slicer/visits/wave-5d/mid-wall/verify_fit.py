"""Check exact ports and physical relationships for the mid-trimester wall slice."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from assetkit.ultrasound.runtime import runtime_file

import numpy as np
import pymeshlab
from build import (
    FIT,
    REPO,
    STYLE,
    crop_segments,
    fit,
    project,
    read,
    scan_intersections,
)
from build import part as read_part
from worked_slicer.pregnancy_runtime import modules


def contains(body, point):
    # An independent ray from the landmark tests the closed packed shell.
    triangles = body.triangles
    start = triangles[:, 0]
    edge_a = triangles[:, 1] - start
    edge_b = triangles[:, 2] - start
    ray = np.array([0.327, 0.569, 0.753])
    cross = np.cross(ray, edge_b)
    determinant = np.einsum("ij,ij->i", edge_a, cross)
    valid = np.abs(determinant) > 1e-10
    inv = np.divide(1, determinant, out=np.zeros_like(determinant), where=valid)
    delta = point - start
    u = np.einsum("ij,ij->i", delta, cross) * inv
    q = np.cross(delta, edge_a)
    v = np.einsum("ij,j->i", q, ray) * inv
    t = np.einsum("ij,ij->i", edge_b, q) * inv
    hit = t[valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-8)]
    return bool(len(np.unique(np.round(hit, 7))) % 2)


def check_ports(temp, output):
    replay = temp / "replay-exports"
    fit.write(replay)
    ports, bodies = {}, {}
    for key in STYLE:
        spec, body = read_part(key)
        ref = spec["ref"]
        owner = load_recipe_asset(REPO / ref['record'])
        claim = next(
            e
            for r in owner["revisions"]
            if r["revisionId"] == ref["revision"]
            for e in r["exports"]
            if e["id"] == ref["export"]
        )
        source = REPO / claim["path"]
        if ref["record"] == FIT and (replay / f"{key}.mesh").read_bytes() != source.read_bytes():
            raise ValueError(f"Clean replay differs from {key}")
        command = [
            "assetkit",
            "check-port",
            f"{ref['asset']}@{ref['revision']}:{ref['export']}",
            "--record",
            ref["record"],
            "--path",
            claim["path"],
            "--sha256",
            spec["sha256"],
            "--bytes",
            str(spec["bytes"]),
            "--triangles",
            str(len(body.faces)),
        ]
        check = subprocess.run(command, cwd=REPO, text=True, capture_output=True)
        if check.returncode:
            raise ValueError(check.stderr)
        mesh_set = pymeshlab.MeshSet()
        mesh_set.add_mesh(pymeshlab.Mesh(body.vertices, body.faces.astype(np.int32)))
        mesh_set.compute_selection_by_self_intersections_per_face()
        intersections = int(mesh_set.current_mesh().face_selection_array().sum())
        if not body.is_watertight or not body.is_winding_consistent or intersections:
            raise ValueError(f"Invalid topology for {key}: {intersections} intersecting faces")
        ports[key] = dict(
            identity=json.loads(check.stdout),
            topology=dict(
                selfIntersectingFaces=intersections,
                watertight=True,
                windingConsistent=True,
                components=len(body.split(only_watertight=False)),
            ),
        )
        bodies[key] = body
        shutil.copyfile(source, temp / spec["file"])
    (output / "ports.json").write_text(json.dumps(ports, indent=2) + "\n")
    return bodies


def recheck_midline(abnormal, bodies):
    transverse = next(c for c in abnormal["chapters"] if c["id"] == "insertion")
    scene_points = np.asarray(
        abnormal["accuracy"]["insertion"]["calipers"]["wall-neck"]["candidateSceneEndpointsMm"]
    )
    origin = np.mean(scene_points, axis=0)
    path = [origin - np.array([0.0, distance, 0.0]) for distance in (0, 1, 2, 3.5, 4.5)]
    if any(
        contains(bodies["open-fetus"], point) or contains(bodies["wall-rim"], point)
        for point in path
    ):
        raise ValueError("Abnormal abdominal wall caps the open central neck")
    if not contains(bodies["fetus"], path[-1]):
        raise ValueError("The intact-wall negative is ineffective at the clear neck")
    measured = [fit.local(point).tolist() for point in scene_points]
    (mark,) = transverse["marks"]
    center, direction = [np.asarray(mark["lineMm"][key]) for key in ("point", "direction")]
    edges = crop_segments(bodies["wall-rim"], transverse["pose"])
    crossings = scan_intersections(edges, center, direction)
    if len(crossings) != 4 or not crossings[1] < 0 < crossings[2]:
        raise ValueError("The open wall ruler lacks two real opposing rim chords")
    return dict(
        clearNeckLocalMm=[fit.local(point).tolist() for point in path],
        intactWallNegative=True,
        rimCrossingsOnLineMm=crossings.tolist(),
        candidateLocalEndpointsMm=measured,
    )


def continuous_lesion(bodies):
    bowel_mesh = bodies["bowel"]
    local = fit.local(bowel_mesh.vertices)
    _r, depth = fit.opening(local.T)
    in_sac = depth >= 0
    exterior, _side = fit.sac(local[in_sac].T)
    minimum, maximum = float(depth.min()), float(depth.max())
    if not minimum < -4 < 5 < maximum or float(exterior.max()) > 0.015:
        raise ValueError("Bowel no longer travels through the neck beneath the membrane")
    if (
        len(bowel_mesh.split(only_watertight=False)) != 1
        or len(bodies["membrane"].split(only_watertight=False)) != 1
    ):
        raise ValueError("Bowel or membrane is disconnected")
    apex = fit.maternal(fit.APEX)
    membrane_vertices = bodies["membrane"].vertices
    around = membrane_vertices[np.linalg.norm(membrane_vertices - apex, axis=1) < 1.5]
    joined = [point for point in around if contains(bodies["altered-cord"], point)]
    if len(joined) < 2 or not contains(bodies["altered-cord"], apex):
        raise ValueError("The altered cord has lost apical attachment")
    if contains(bodies["native-cord"], apex):
        raise ValueError("Intact cord incorrectly intersects the affected apical site")
    distal = fit.maternal(fit.CORD_PATH[-1])
    if not all(
        contains(bodies[part], distal) for part in ("altered-cord", "native-cord", "placenta")
    ):
        raise ValueError("One of the connected cord meshes misses the governed placental surface")
    fetal = fit.GESTATION.cord_path[0]
    if not all(contains(bodies[part], fetal) for part in ("native-cord", "fetus")):
        raise ValueError("The intact insertion no longer meets the fetal wall")
    return dict(
        connectedBowel=True,
        continuousMembrane=True,
        bowelMinMaxDepthFromRimMm=[minimum, maximum],
        maxSignedBowelOutsideSac=float(exterior.max()),
        apexMm=apex.tolist(),
        overlappingApexBoundaryVertices=len(joined),
        distalPlacentalJoinMm=distal.tolist(),
        unaffectedFetalCordInsertionMm=fetal.tolist(),
    )


def actual_interfaces(visits, bodies):
    result = {}
    for kind, visit in visits.items():
        panel = next(c for c in visit["chapters"] if c["id"] == "fluid")
        (mark,) = panel["marks"]
        pocket = visit["accuracy"]["fluid"]["calipers"]["dvp"]
        upper, lower = np.asarray(pocket["candidateSceneEndpointsMm"])
        beam = (lower - upper) / np.linalg.norm(lower - upper)
        contacts = [upper - 0.20 * beam, lower + 0.20 * beam]
        goals = ["open-fetus" if kind == "abnormal" else "fetus", "uterus"]
        if not all(
            contains(bodies[part], point) for part, point in zip(goals, contacts, strict=True)
        ):
            raise ValueError("Missing physical fetal/tissue boundary on the selected line")
        # Test packed 3D meshes without the scan plane or material renderer.
        occupied = [bodies[token.removeprefix("wall-")] for token in mark["clearOf"]]
        for xyz in np.linspace(upper + 0.10 * beam, lower - 0.10 * beam, 81):
            if not contains(bodies["amniotic-cavity"], xyz) or any(
                contains(body, xyz) for body in occupied
            ):
                raise ValueError("An obstacle interrupts the selected native fluid span")
        result[kind] = {
            "originalCaseValueMm": 45.0,
            "qualifiedSelectedLineMm": pocket["candidateLengthMm"],
            "exactPocketEndpointsMm": pocket["referenceSceneEndpointsMm"],
            "registeredPocketEndpointsMm": [upper.tolist(), lower.tolist()],
            "exitsIntoTissue": dict(
                zip(goals, [point.tolist() for point in contacts], strict=True)
            ),
            "nativeFluidFieldOnSavedLine": [
                float(fit.GESTATION.fluid_constraint(tuple(point)))
                for point in [upper, (upper + lower) / 2, lower]
            ],
        }
    cervix = next(c for c in visits["normal"]["chapters"] if c["id"] == "mid-cervix")
    port = fit.GESTATION.cervical_opening
    if not len(crop_segments(bodies["cervical-canal"], cervix["pose"])):
        raise ValueError("The actual cervical-canal section is invisible")
    return dict(
        nativePocketByVisit=result,
        cervicalOsNativeMm=port.tolist(),
        cervicalOsCropProjectionMm=project(cervix["pose"], port).tolist(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    temp = args.bundle / "cpu"
    organized = temp / "worked/tours/pregnancy"
    organized.mkdir(parents=True, exist_ok=True)
    for target in (temp / "mesh-slicer.js", temp / "worked/mesh-slicer.js"):
        shutil.copyfile(runtime_file(REPO, "mesh-slicer.js"), target)
    for key, value in modules("pregnancy-mid").items():
        (organized / key).write_bytes(value)
    bodies = check_ports(temp, args.bundle)
    visits = {
        kind: read(args.bundle / f"{kind}.json") for kind in ("normal", "abnormal", "limited")
    }
    abnormal = visits["abnormal"]
    results = dict(
        openNeck=recheck_midline(abnormal, bodies),
        lesion=continuous_lesion(bodies),
        fluidAndCervix=actual_interfaces(visits, bodies),
    )
    (args.bundle / "relationships.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
