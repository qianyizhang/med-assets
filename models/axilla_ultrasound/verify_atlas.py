"""Verify the exact atlas-adapted axillary export and matching scan delivery."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import point_cloud_utils as pcu
from verify import disconnected_vertex_links, metrics, nesting, unpack

OWNER = Path(__file__).resolve().parent


def distances(source, target):
    vertices, faces = source
    triangles = vertices[faces]
    samples = np.concatenate(
        (
            vertices,
            triangles.mean(axis=1),
            ((triangles + np.roll(triangles, 1, axis=1)) / 2).reshape(-1, 3),
        )
    )
    errors = pcu.closest_points_on_mesh(
        np.ascontiguousarray(samples), *(np.ascontiguousarray(a) for a in target)
    )[0]
    return {
        "p95Mm": float(np.percentile(errors, 95)),
        "maxMm": float(errors.max()),
        "worstRasMm": samples[errors.argmax()].tolist(),
    }


def bidirectional(original, candidate):
    return {
        "referenceToExport": distances(original, candidate),
        "exportToReference": distances(candidate, original),
    }


def read_npz(path):
    with np.load(path, allow_pickle=False) as data:
        return data["vertices"], data["faces"].astype(np.int32)


def verify_export(geometry, name, reference_name, config, first, second, sweep):
    candidate = first / f"{name}.mesh"
    raw = candidate.read_bytes()
    if raw != (second / candidate.name).read_bytes():
        raise ValueError(f"Clean atlas-adapted replays differ for {name}")
    if raw != (sweep / "scenes" / f"{name.replace('-', '_')}.mesh").read_bytes():
        raise ValueError(
            f"Atlas-adapted scan delivery differs from the exact packed mesh for {name}"
        )
    scene = unpack(candidate, config["millimetresPerUnit"])
    points, faces = scene
    topology = geometry.topology(points, faces)
    topology["disconnectedVertexLinks"] = disconnected_vertex_links(geometry, faces)
    if (
        topology["components"] != 1
        or topology["euler"] != 2
        or topology["signedVolumeMm3"] <= 0
        or any(
            topology[key]
            for key in (
                "openEdges",
                "nonmanifoldEdges",
                "misorientedSharedEdges",
                "degenerateTriangles",
                "intersectingNonincidentPairs",
                "disconnectedVertexLinks",
            )
        )
    ):
        raise ValueError(f"Atlas-adapted export fails closed outward-shell topology: {name}")
    if len(faces) != config["ports"][name]["triangles"]:
        raise ValueError(f"Unexpected atlas-adapted teaching triangle count for {name}")
    report = {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "triangles": len(faces),
        "doubleCleanReplay": True,
        "topology": topology,
        "closedTeachingReferenceDistance": bidirectional(
            read_npz(first / f"{reference_name}-reference.npz"), scene
        ),
    }
    if name == "axillary-node":
        report["placedHraSourceDistance"] = bidirectional(
            read_npz(first / "capsule-reference.npz"), scene
        )
    return report, scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("previous_sweep", type=Path)
    parser.add_argument("candidate_sweep", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    config = json.loads((OWNER / "atlas_reference.json").read_bytes())
    geometry = metrics("wave-1")
    detail, meshes = {}, {}
    for name, ref in (("axillary-node", "closed-capsule"), ("fatty-hilum", "modeled-hilum")):
        detail[name], meshes[name] = verify_export(
            geometry, name, ref, config, args.first, args.second, args.candidate_sweep
        )
    enclosure = nesting(geometry, meshes["axillary-node"], meshes["fatty-hilum"])
    if enclosure["intersectingNonincidentPairs"] or not np.isclose(
        enclosure["hilumInteriorWinding"], 1
    ):
        raise ValueError("The modeled hilar echo envelope breaches the atlas-adapted capsule")
    if (args.candidate_sweep / "sweep.js").read_bytes() != (
        args.previous_sweep / "sweep.js"
    ).read_bytes():
        raise ValueError("Atlas-adapted sweep changed the original probe poses")
    for name in ("torso", "axillary_muscle", "axillary_vein", "axillary_artery"):
        path = f"scenes/{name}.mesh"
        if (args.candidate_sweep / path).read_bytes() != (args.previous_sweep / path).read_bytes():
            raise ValueError(f"Unexpected change to retained regional context: {path}")
    receipt = json.loads((args.candidate_sweep / "verification.json").read_bytes())
    expected_raster = {key.replace("-", "_"): value["sha256"] for key, value in detail.items()}
    if receipt["framesChecked"] != 49 or receipt["rasterSceneAssets"] != expected_raster:
        raise ValueError(
            "The matched acquisition was not sampled from both exact atlas-adapted ports"
        )
    rendered = {
        kind: [
            name
            for name in [f"media/{kind}-{i:02}.webp" for i in range(49)]
            if (args.candidate_sweep / name).read_bytes()
            != (args.previous_sweep / name).read_bytes()
        ]
        for kind in ("scan", "section")
    }
    if any(
        f"media/{kind}-{frame:02}.webp" not in changes
        for kind, changes in rendered.items()
        for frame in config["protectedFrames"]
    ):
        raise ValueError("A protected atlas-adapted scan or overlay did not change")
    result = {
        "placement": json.loads((args.first / "placement.json").read_bytes()),
        "ports": detail,
        "enclosure": enclosure,
        "acquisition": {
            "framesChecked": receipt["framesChecked"],
            "matchedRasterPorts": expected_raster,
            "unchangedPoseBytes": True,
            "unchangedRegionalContextMeshes": 4,
            "changedScanFrames": len(rendered["scan"]),
            "changedOverlayFrames": len(rendered["section"]),
            "savedFrames": receipt["frames"],
        },
    }
    with args.receipt.open("x") as target:
        target.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
