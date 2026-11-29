"""Measure cleanly imported first-trimester ports against the fixed modeled reference."""

import argparse
import importlib.util
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import read_poses, validate_mesh

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parents[1] / "records/campaigns/ultrasound-refinement"
LIMIT_MM = 1.5
LIMIT_PX = 1.0
PROTECTED = {
    "fetus": (("pregnancy-fetus", 0), ("pregnancy-fetus", 12), ("pregnancy-fetus", 48)),
    "amniotic-fluid": (("pregnancy-placenta", 12), ("pregnancy-placenta", 48)),
    "uterus": (("pregnancy-placenta", 12), ("pregnancy-placenta", 48)),
    "placenta": (("pregnancy-placenta", 12), ("pregnancy-placenta", 48)),
}


def campaign_metrics(wave):
    spec = importlib.util.spec_from_file_location(
        "geometry_metrics", CAMPAIGN / wave / "measure.py"
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot import {wave} geometry metrics")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unpack(path, scale):
    raw = path.read_bytes()
    validate_mesh(raw, path)
    v, f = struct.unpack_from("<2I", raw)
    vertices = scale * np.frombuffer(raw, "<f4", v * 3, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, "<u4", f * 3, 8 + 12 * v).reshape(-1, 3)
    return (vertices, faces), dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), triangles=f)


def protected_cuts(metrics, baseline, part, reference, candidate, scale):
    comparisons = []
    for sweep, frame in PROTECTED[part]:
        pose = read_poses(baseline / sweep / "sweep.js")[frame]
        anchor = np.asarray(pose["contact"]) * scale
        normal = metrics.unit_vector(np.cross(pose["width"], pose["beam"]))
        original = metrics.cut(reference, anchor, normal)
        final = metrics.cut(candidate, anchor, normal)
        if not len(original) or not len(final):
            raise ValueError(f"{sweep} frame {frame} lost the {part} teaching cut")
        raw_to_final = metrics.compare(original, final)
        final_to_raw = metrics.compare(final, original)
        comparisons.append(
            dict(
                sweep=sweep,
                frame=frame,
                referenceToCandidate=raw_to_final,
                candidateToReference=final_to_raw,
            )
        )
    return comparisons


def check_port(metrics, silhouette, config, part, replay, baseline, include_silhouette):
    scale = config["millimetresPerUnit"]
    with np.load(replay / f"{part}.npz", allow_pickle=False) as source:
        rv, rf = source["reference_vertices"], source["reference_faces"]
        fv, ff = source["faired_vertices"], source["faired_faces"]
    candidate, identity = unpack(replay / f"{part}.mesh", scale)
    v, f = candidate
    final, reference = v[f], rv[rf]
    topo = metrics.topology(v, f)
    edges = f[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, shells = metrics.connectivity(edges)
    a, b, c = final.transpose(1, 0, 2)
    shell_volumes = np.bincount(shells[f[:, 0]], weights=metrics.dot(a, np.cross(b, c)) / 6)
    topo["shellSignedVolumesMm3"] = sorted(shell_volumes.tolist())
    result = dict(export=identity, topology=topo)
    failures = []
    if (
        any(
            topo[name]
            for name in (
                "openEdges",
                "nonmanifoldEdges",
                "misorientedSharedEdges",
                "degenerateTriangles",
                "intersectingNonincidentPairs",
            )
        )
        or topo["signedVolumeMm3"] <= 0
        or topo["components"] != config["ports"][part]["components"]
    ):
        failures.append("Topology differs from the expected oriented, closed anatomy")
    if (shell_volumes > 0).sum() != 1 or (shell_volumes == 0).any():
        failures.append("Expected one outward exterior and inward winding on any enclosed wall")
    if not 1500 <= len(f) <= 8000:
        failures.append("Triangle budget exceeded")
    print(f"{part}: {len(f)} triangles, {topo}", flush=True)
    result["referenceToCandidate"] = metrics.compare(reference, final)
    result["candidateToReference"] = metrics.compare(final, reference)
    if any(
        result[key]["maxMm"] > LIMIT_MM for key in ("referenceToCandidate", "candidateToReference")
    ):
        failures.append("Bidirectional 3D distance exceeds 1.5 mm")
    result["axisExtremaMaxMm"] = float(
        max(abs(v.min(0) - rv.min(0)).max(), abs(v.max(0) - rv.max(0)).max())
    )
    if result["axisExtremaMaxMm"] > LIMIT_MM:
        failures.append("Scene-axis extrema shift exceeds 1.5 mm")
    result["protectedCuts"] = protected_cuts(metrics, baseline, part, reference, final, scale)
    if include_silhouette:
        result["turningSilhouette"] = silhouette(fv[ff], final, 3)
        if result["turningSilhouette"]["maximumDeparturePx"] > LIMIT_PX:
            failures.append("Turning silhouette exceeds one teaching pixel")
    result["failures"] = failures
    print(
        f"{part}: {[(key, result.get(key)) for key in ('referenceToCandidate', 'candidateToReference', 'turningSilhouette', 'failures')]}",
        flush=True,
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("baseline_sweeps", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--only", choices=tuple(PROTECTED))
    parser.add_argument("--skip-silhouette", action="store_true")
    args = parser.parse_args()
    config = json.loads((HERE / "reference.json").read_bytes())
    metrics = campaign_metrics("wave-1")
    silhouette = campaign_metrics("wave-1b").silhouette
    result = {
        part: check_port(
            metrics,
            silhouette,
            config,
            part,
            args.replay,
            args.baseline_sweeps,
            not args.skip_silhouette,
        )
        for part in config["ports"]
        if args.only is None or part == args.only
    }
    with args.report.open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    if any(report["failures"] for report in result.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
