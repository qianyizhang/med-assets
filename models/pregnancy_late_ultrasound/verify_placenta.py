"""Check the atlas-derived shell, modeled fit and saved placental sections."""

import argparse
import json
from pathlib import Path

import numpy as np
from build_abdomen import ImagingGrid
from build_gestational import read_tracks, sample_section
from delivery import read_poses
from gestational_anatomy import Gestation
from rebuild_placenta import load_config
from verify import unpack
from verify_pregnancy import plane_segments, rasterize

from med_assets import mesh_topology
from med_assets.ultrasound import mesh_measurement

def cord_ray(local, faces, point):
    """Intersect the case's anterior axis through the existing cord endpoint."""
    a, b, c = local[faces].transpose(1, 0, 2)
    u, v, w = (b - a)[:, [0, 2]], (c - a)[:, [0, 2]], (point - a)[:, [0, 2]]
    determinant = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    valid = np.abs(determinant) > 1e-10
    a, b, c, u, v, w, determinant = (arr[valid] for arr in (a, b, c, u, v, w, determinant))
    s = (w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]) / determinant
    t = (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / determinant
    hits = (s >= 0) & (t >= 0) & (s + t <= 1)
    y = a[:, 1] + (b[:, 1] - a[:, 1]) * s + (c[:, 1] - a[:, 1]) * t
    crossings = np.unique(np.round(y[hits], 8))
    if len(crossings) % 2:
        raise ValueError("Placental cord ray has an unpaired boundary")
    (interval,) = [pair for pair in crossings.reshape(-1, 2) if pair[0] < point[1] < pair[1]]
    return {
        "cordEndpointLocalMm": point.tolist(),
        "placentalIntervalLocalAnteriorMm": interval.tolist(),
        "minInsideDepthAlongAnteriorRayMm": float(abs(interval - point[1]).min()),
    }


def check_geometry(model, vertices, faces, fitted):
    triangles = vertices[faces]
    topology = mesh_topology.topology(vertices, faces)
    faults = (
        "openEdges",
        "nonmanifoldEdges",
        "misorientedSharedEdges",
        "degenerateTriangles",
        "intersectingNonincidentPairs",
    )
    if (
        (topology["components"], topology["euler"]) != (1, 2)
        or topology["signedVolumeMm3"] <= 0
        or any(topology[name] for name in faults)
    ):
        raise ValueError(f"Invalid placental shell: {topology}")
    exterior = mesh_measurement.samples(triangles)
    local = np.asarray(model.local_coordinates(vertices.T)).T
    fetus = float(model.fetus(model.local_coordinates(exterior.T)).min())
    skin = -float(model.torso(exterior.T).max())
    uterus = -float(model.uterine_contour(exterior.T, 6).max())
    if min(fetus, skin, uterus) <= 0:
        raise ValueError(
            "Placental shell intersects the fetus or extends outside the maternal envelope"
        )
    if model.stage.placenta_side != 1 or np.median(local[:, 1]) <= 0:
        raise ValueError("Placental placement no longer occupies the modeled anterior site")
    cord = cord_ray(local, faces, np.asarray(model.local_coordinates(model.cord_path[-1])))
    return {
        "topology": topology,
        "localBoundsMm": [local.min(0).tolist(), local.max(0).tolist()],
        "sampledFetusClearanceFieldMm": fetus,
        "sampledSkinClearanceFieldMm": skin,
        "sampledOuterUterusClearanceFieldMm": uterus,
        "cordAttachment": cord,
        "packedToAdaptedSource": mesh_measurement.compare(triangles, fitted),
        "adaptedSourceToPacked": mesh_measurement.compare(fitted, triangles),
    }


def check_sections(path, stage, model, mesh):
    results = []
    for track in read_tracks():
        if track["pregnancyStage"] != "late":
            continue
        poses = read_poses(stage / track["id"] / "sweep.js")
        grid = ImagingGrid(track["sectorDepthMm"])
        for stop in track["stops"]:
            frame = stop["frame"]
            pose = poses[frame]
            _, old, _ = sample_section(model, track, grid, pose)
            scan, masks, labels = sample_section(model, track, grid, pose, {"placenta": mesh})
            independent = rasterize(plane_segments(path, pose, track["voxelMm"]), grid)
            if not np.array_equal(independent, masks["placenta"]) or not np.array_equal(
                masks["placenta"], labels["placenta"]
            ):
                raise ValueError(
                    f"Placental mesh and overlay differ at {track['id']} frame {frame}"
                )
            if np.any(labels["placenta"] & labels["fetus"]):
                raise ValueError(
                    f"Placental overlay crosses the fetus at {track['id']} frame {frame}"
                )
            results.append(
                {
                    "sweep": track["id"],
                    "frame": frame,
                    "previousPlacentaPixels": int(old["placenta"].sum()),
                    "updatedPlacentaPixels": int(masks["placenta"].sum()),
                    "editedPlacentaMaskPixels": int((old["placenta"] ^ masks["placenta"]).sum()),
                    "rasterShape": list(scan.shape),
                }
            )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("baseline_sweeps", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    config = load_config()
    path = args.replay / "placenta.mesh"
    scale = config["millimetresPerUnit"]
    (vertices, faces), identity = unpack(path, scale)
    if not 4000 <= len(faces) <= 8000:
        raise ValueError("Placental export exceeds its allowed triangle range")
    with np.load(args.replay / "adapted-source.npz", allow_pickle=False) as source:
        fitted = source["vertices"][source["faces"]]
    model = Gestation("late")
    overview = check_geometry(model, vertices, faces, fitted)
    result = {
        "export": identity,
        "source": config["source"],
        **overview,
        "sections": check_sections(path, args.baseline_sweeps, model, (vertices / scale, faces)),
    }
    with args.report.open("x") as lines:
        lines.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
