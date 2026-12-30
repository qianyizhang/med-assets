"""Check the 40 shared skeleton components against two local BodyParts3D ZIPs."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from assetkit.comparison import _glb
from assetkit.components import identifiers
from med_assets.artifacts import verify_bytes
from med_assets.gallery_recovery import replay_input
from med_assets.triangle_geometry import oriented

ROOT = Path(__file__).resolve().parents[1]
HEADER = b"# Compatibility version"
NOTICE = (
    b"#\n# Please refer to the following page for license information:\n"
    b"# https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html\n#\n#\n"
)


def member(archive, path, claim):
    # A changed notice can be proved independently. Never repack the archive
    # or rewrite a publisher attribution on disk.
    info = archive.getinfo(path)
    if info.file_size > claim["bytes"]:
        raise ValueError(f"Oversize member {path}")
    raw = archive.read(info)
    if hashlib.sha256(raw).hexdigest() == claim["sha256"]:
        return raw, False
    header, marker, body = raw.partition(HEADER)
    if header != NOTICE or not marker:
        raise ValueError(f"Unrecognized source change: {path}")
    original = (ROOT / "sources/datasets/marrow-comparison-v1/BP3D-FJ3365.obj").read_bytes()
    historical = original.partition(HEADER)[0] + marker + body
    verify_bytes(historical, dict(claim, path=path))
    return raw, True


def compare_obj(raw, part, triangles):
    lines = raw.splitlines()
    coords = np.array([list(map(float, s.split()[1:4])) for s in lines if s.startswith(b"v ")])
    faces = np.array(
        [[int(w.split(b"/")[0]) - 1 for w in s.split()[1:]] for s in lines if s.startswith(b"f ")]
    )
    if faces.shape[1] != 3 or faces.min() < 0 or faces.max() >= len(coords):
        raise ValueError(f"Invalid triangle indices: {part}")
    points = (coords[:, [0, 2, 1]] * [1, 1, -1] * 0.001).astype("<f4")
    a, b, c = points[faces].transpose(1, 0, 2)
    degenerate = np.all(np.cross(b - a, c - a) == 0, axis=1)
    if degenerate.sum() != (2 if part == "FJ1275" else 0):
        raise ValueError(f"Unexpected degenerate faces: {part}")
    # Compare by coordinate, preserving orientation and multiplicity across seam splits.
    _, ids = np.unique(
        np.concatenate((points, triangles.reshape(-1, 3))), axis=0, return_inverse=True
    )
    ids = ids.ravel()
    if not np.array_equal(
        oriented(ids[faces[~degenerate]]), oriented(ids[len(points) :].reshape(-1, 3))
    ):
        raise ValueError(f"Source surface differs: {part}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isa", type=Path, required=True)
    parser.add_argument("--partof", type=Path, required=True)
    args = parser.parse_args()
    recipe = json.loads((ROOT / "models/skeleton/recipes/teaching-economy-r01.json").read_bytes())
    pin = recipe["source"]
    parts = _glb(verify_bytes(replay_input(ROOT, pin).read_bytes(), pin), {})
    names = identifiers(parts)
    sources = ROOT / "sources/datasets"
    body, head = [
        json.loads((sources / f"bp3d-4.0-{area}-studies/external-source-map.json").read_bytes())[
            "members"
        ]
        for area in ("body", "head")
    ]
    studies = json.loads(
        (ROOT / "assemblies/skeletal-teaching/source/dependencies.json").read_bytes()
    )
    with ZipFile(args.isa) as isa, ZipFile(args.partof) as partof:
        changed = 0
        for key, claim in [(f"FJ{i}", head[f"FJ{i}"]) for i in range(1254, 1282)] + [
            (r["id"], r) for r in studies["components"]
        ]:
            if claim["sha256"] != body[key]["sha256"]:
                raise ValueError(f"Conflicting BP3D pin: {key}")
            if "archive_member" in claim:
                raw, new = member(partof, claim["archive_member"], claim)
            else:
                path = next(
                    row["member"]
                    for row in claim["verifiedMatchingArchiveMembers"]
                    if row["archiveId"] == "isa"
                )
                raw, new = member(isa, path, claim)
            compare_obj(raw, key, parts[names[key]])
            changed += int(new)
    print(
        f"28 teeth and {len(studies['components'])} skeletal parts match. {changed} publisher notices differed. Archive identities were not substituted."
    )


if __name__ == "__main__":
    main()
