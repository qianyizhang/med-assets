"""Find maternal ray seats at both isolated arterial sites."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
from pathlib import Path

import numpy as np
from delivery import decode_mesh

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
MODEL = REPO / "models/pregnancy_late_ultrasound/asset.record.json"


def unit(values):
    return values / np.linalg.norm(values)


class RayBody:
    def __init__(self, path):
        points, faces = decode_mesh(path.read_bytes(), path)
        xyz = points[faces] * 1.5
        self.start = xyz[:, 0]
        self.a = xyz[:, 1] - self.start
        self.b = xyz[:, 2] - self.start
        self.normal = np.cross(self.a, self.b)

    def cut(self, point, direction):
        h = np.cross(direction, self.b)
        determinant = np.einsum("ij,ij->i", self.a, h)
        active = np.abs(determinant) > 1e-10
        index = np.flatnonzero(active)
        offset = point - self.start[index]
        factor = 1 / determinant[index]
        u = np.einsum("ij,ij->i", offset, h[index]) * factor
        q = np.cross(offset, self.a[index])
        v = np.einsum("ij,j->i", q, direction) * factor
        depth = np.einsum("ij,ij->i", self.b[index], q) * factor
        inside = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8)
        return np.sort(depth[inside])

    def occupied(self, point):
        hits = self.cut(point, unit(np.array([0.329, 0.592, 0.737])))
        return len(np.unique(np.round(hits[hits > 1e-8], 7))) % 2 == 1


def mesh(record, revision, export):
    data = load_recipe_asset(record)
    row = next(
        row
        for rev in data["revisions"]
        if rev["revisionId"] == revision
        for row in rev["exports"]
        if row["id"] == export
    )
    return RayBody(REPO / row["path"])


def steer(site, torso, blockers, previous):
    gate = np.asarray(site["gateRasMm"])
    tangent = np.asarray(site["arteryTangent"])
    rows = []
    # Search inward directions on the forward half-space, then ray cast
    # the entire anterior acoustic path against the fetal and placental ports.
    for x in np.arange(-1.1, 1.11, 0.05):
        for z in np.arange(-1.35, 1.36, 0.05):
            beam = unit(np.array([x, -1.0, z]))
            angle = np.degrees(np.arccos(np.clip(abs(np.dot(beam, tangent)), 0, 1)))
            if angle >= 56:
                continue
            collision = []
            for body in blockers:
                hits = body.cut(gate, beam)
                collision.extend(hits[hits < -0.05].tolist())
            if collision:
                continue
            hits = torso.cut(gate, beam)
            if not len(hits) or hits.min() >= 0 or not 35 < -hits.min() < 145:
                continue
            contact = gate + beam * hits.min()
            tilt = np.degrees(np.arccos(np.clip(np.dot(beam, previous), -1, 1)))
            score = tilt + max(0, angle - 50) * 0.17
            rows.append((score, angle, tilt, beam.tolist(), contact.tolist(), float(-hits.min())))
    if not rows:
        return None
    rank, angle, tilt, beam, contact, depth = min(rows, key=lambda row: row[0])
    beam = np.array(beam)
    width = unit(tangent - np.dot(tangent, beam) * beam)
    return {
        "angleDeg": float(angle),
        "angleChangeFromOriginalDeg": float(tilt),
        "beam": beam.tolist(),
        "width": width.tolist(),
        "contactRasMm": contact,
        "gateRasMm": gate.tolist(),
        "visiblePathMm": depth,
        "centerlineRasMm": site["centerlineRasMm"],
        "eligibleRays": len(rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    data = json.loads(args.frozen.read_bytes())
    inputs = json.loads((args.bundle / "artery-geometry.json").read_bytes())
    torso = mesh(MODEL, "r06", "torso")
    fetus = mesh(MODEL, "r03", "fetus")
    placenta = mesh(MODEL, "r04", "placenta")
    result = {}
    for old, new in (("ua", "node-6"), ("ua-repeat", "node-8")):
        chapter = next(ch for ch in data["tracks"] if ch["chapter"]["id"] == old)
        previous = np.array(chapter["maternalPlanes"][-1]["beam"])
        result[new] = steer(inputs["sites"][new], torso, [fetus, placenta], previous)
    (args.bundle / "steering.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
