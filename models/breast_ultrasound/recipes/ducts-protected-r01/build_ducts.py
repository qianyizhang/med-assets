"""Replay the survey and focused anatomy derivatives from the exact HRA source."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import numpy as np

from breast_anatomy import load_reference, mammary_reference
from delivery import decode_mesh
from geometry import VOXEL_MM
from med_assets.artifacts import verify_bytes, verify_payload
from prepare_scenes import mesh_bytes
from rebuild import case_reference, concatenate, repair_duct_contacts, submesh
from solver_runtime import TRIANGLE_CAP, reduce_one, solver_input

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SLOT = "lactiferous_ducts"


def surface_identity(body):
    points, faces = body
    packed = points.astype("<f8").tobytes() + faces.astype("<i4").tobytes()
    return sha256(packed).hexdigest()


def native_wall(current):
    vertices, faces = current
    shells = []
    for side in (1, -1):
        section = submesh(vertices, faces, (vertices[faces, 0] * side > 0).all(1))
        shells.extend(repair_duct_contacts(*section))
    return concatenate(shells)


def route_inputs(repo, route, expected):
    archive_path = verify_payload(repo / expected["archive"]["path"], expected["archive"])
    with ZipFile(archive_path) as archive:
        stock = expected["stock"]
        verify_bytes(archive.read(f'geometry/{stock["sha256"]}.mesh'), stock)
        raw_poses = verify_bytes(archive.read("poses.json"), expected["poses"])
        saved_poses = json.loads(raw_poses)
        if len(saved_poses) != 49:
            raise ValueError(f"{route} lacks the 49 frozen poses")
        nipple = expected["papilla"]
        if "member" in nipple:
            raw_papilla = verify_bytes(archive.read(nipple["member"]), nipple)
        else:
            path = verify_payload(repo / nipple["path"], nipple)
            raw_papilla = path.read_bytes()
    points, faces = decode_mesh(raw_papilla, f"{route}/nipple")
    papilla = (points.astype(float) * VOXEL_MM, faces.astype(np.int32))
    return [saved_poses[frame] for frame in expected["frames"]], papilla


def build(repo, skin, compiler, output):
    expected = json.loads((HERE / "inputs.json").read_bytes())
    for package, version_expected in expected["pythonPackages"].items():
        if version(package) != version_expected:
            raise ValueError(f"Use {package}=={version_expected}")
    for item in expected["sourceFiles"]:
        verify_payload(repo / item["path"], item)
    donor = expected["donor"]
    selection = mammary_reference(repo, required_nodes=donor["parts"])
    if (selection.path, selection.sha256, selection.bytes) != (
        donor["path"], donor["sha256"], donor["bytes"]
    ):
        raise ValueError("The normal mammary donor selector differs from the exact HRA input")
    load_reference(repo, selection, donor["parts"])
    verify_payload(skin, expected["skin"])
    original = json.loads((repo / "models/breast_ultrasound/reference.json").read_bytes())
    stock = case_reference(original, skin)
    output.mkdir()
    if expected["compiler"] not in subprocess.check_output([str(compiler), "--version"], text=True):
        raise ValueError("Use the pinned Apple Clang compiler")
    library = output / "solver.dylib"
    subprocess.run([str(compiler), "-std=c++20", "-O3", "-ffp-contract=off", "-Wall", "-Wextra",
                    "-dynamiclib", str(HERE / "solver.cpp"), "-o", str(library)], check=True)
    receipts = {}
    for route, spec in expected["routes"].items():
        current = stock[spec["caseReference"]]
        verify_bytes(mesh_bytes(current[0] / VOXEL_MM, current[1]), spec["stock"])
        dense = native_wall(current)
        if surface_identity(dense) != spec["denseConnectivityAndCoordinatesSha256"]:
            raise ValueError(f"Exact 44-shell display envelopes differ for {route}")
        poses, papilla = route_inputs(repo, route, spec)
        _, data = solver_input(current, dense, spec["frames"], poses, papilla)
        count, faces, feedback = reduce_one(library, data)
        if count != TRIANGLE_CAP:
            raise ValueError(f"{route} does not reach the sealed {TRIANGLE_CAP} face target: {count}")
        used, indexed = np.unique(faces, return_inverse=True)
        raw = mesh_bytes(data["points"][used] / VOXEL_MM, indexed.reshape(-1, 3))
        payload = spec["candidate"]
        verify_bytes(raw, payload)
        with (output / f"{route}.mesh").open("xb") as stream:
            stream.write(raw)
        receipts[route] = dict(payload, sourceRole=spec["caseReference"], projectionAndCollisionGuards=feedback)
        print(route, payload, flush=True)
    with (output / "replay.json").open("x") as stream:
        stream.write(json.dumps(receipts, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--skin", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, default=Path("/usr/bin/clang++"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.repo.resolve(), args.skin.resolve(), args.compiler, args.output.resolve())


if __name__ == "__main__":
    main()
