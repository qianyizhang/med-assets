"""Screen exact sweep meshes and saved visibility captures before starting a mesh trial."""

import argparse
import json
from functools import cache
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from delivery import decode_mesh
from geometry import FRAME_COUNT
from med_assets.artifacts import HEX64, claim_identity, repo_file, unique_keys, verify_bytes
from med_assets.mesh_topology import topology
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

TRIANGLE_BUDGETS = {"small-subpart": 2_000, "static-organ-or-context": 10_000}
PIXEL_DELTA = 8
Name = Annotated[str, Field(min_length=1)]
Count = Annotated[int, Field(ge=0)]
Frame = Annotated[int, Field(ge=0, lt=FRAME_COUNT)]


class PreflightInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ReceiptPin(PreflightInput):
    path: Name
    sha256: Annotated[str, Field(pattern=HEX64.pattern)]
    bytes: Count


class ExpectedTopology(PreflightInput):
    components: Annotated[int, Field(gt=0)]
    euler: int
    openEdges: Count


class Control(PreflightInput):
    frame: Frame
    camera: Name
    part: Name


class Use(PreflightInput):
    sweep: Name
    part: Name
    frame: Frame
    cameras: Annotated[list[Name], Field(min_length=1)]
    mesh: Name
    mmPerUnit: Annotated[float, Field(gt=0, allow_inf_nan=False)]
    budget: Literal["small-subpart", "static-organ-or-context"]
    economyTarget: Literal[3, 4] = 3
    mode: Literal["default", "optIn"] = "default"
    control: Control
    topology: ExpectedTopology


class Plan(PreflightInput):
    schemaVersion: Literal[1]
    visibility: ReceiptPin
    uses: Annotated[list[Use], Field(min_length=1)]


def receipt_view(receipt, sweep, frame):
    view = receipt["views"][f"{sweep}-{frame}"]
    if view["route"] != sweep or str(view["frame"]) != str(frame):
        raise ValueError(f"Visibility receipt has the wrong sweep or frame for {sweep}/{frame}")
    return view


def changed_pixels(folder, visible, hidden):
    def load(capture):
        path = repo_file(folder, capture["file"])
        raw = verify_bytes(path.read_bytes(), {**capture, "path": str(path)})
        with Image.open(BytesIO(raw), formats=["PNG"]) as image:
            return np.asarray(image.convert("RGB"), dtype=np.int16)

    first, second = load(visible), load(hidden)
    if first.shape != second.shape:
        raise ValueError("Visibility captures have different canvas dimensions")
    return int(np.count_nonzero(np.abs(first - second).max(axis=2) >= PIXEL_DELTA))


def mesh_visibility(folder, view, part, camera):
    states = view["cameras"][camera]
    probe = view["hiddenRoleProbes"][part][camera]
    # In captures without an exterior toggle, the probe is the default role-off image.
    if "file" in probe:
        return {"default": changed_pixels(folder, states["default"], probe)}
    counts = {"default": changed_pixels(folder, states["default"], probe["opaque"])}
    if "optIn" in probe:
        counts["optIn"] = changed_pixels(folder, states["optIn"], probe["optIn"])
    return counts


def preflight(plan_path):
    plan = Plan.model_validate(json.loads(plan_path.read_bytes(), object_pairs_hook=unique_keys))
    folder = plan_path.resolve().parent
    receipt_path = (folder / plan.visibility.path).resolve()
    receipt = json.loads(
        verify_bytes(receipt_path.read_bytes(), plan.visibility.model_dump()),
        object_pairs_hook=unique_keys,
    )
    gallery_digest, gallery_bytes = claim_identity(
        {**receipt["candidate"], "path": "Gallery manifest"}
    )

    # Verify each path before reusing measurements of identical mesh bodies across sweeps.
    @cache
    def mesh_body(path, digest, size):
        return verify_bytes(path.read_bytes(), {"path": str(path), "sha256": digest, "bytes": size})

    @cache
    def mesh_measurement(raw, scale):
        vertices, faces = decode_mesh(raw, "captured mesh")
        stats = topology(vertices.astype(np.float64) * scale, faces)
        stats["unreferencedVertices"] = len(vertices) - len(np.unique(faces))
        return len(faces), stats

    @cache
    def pixel_counts(sweep, frame, part, camera):
        view = receipt_view(receipt, sweep, frame)
        return mesh_visibility(receipt_path.parent, view, part, camera)

    rows = []
    seen = set()
    for use in plan.uses:
        key = (use.sweep, use.part, use.frame)
        if key in seen or len(set(use.cameras)) != len(use.cameras):
            raise ValueError(f"Duplicate mesh use or camera: {'/'.join(map(str, key))}")
        seen.add(key)
        if use.part == use.control.part:
            raise ValueError(f"Positive control must be a different part: {use.sweep}/{use.part}")
        view = receipt_view(receipt, use.sweep, use.frame)
        capture = view["meshes"][use.part]
        try:
            raw = mesh_body((folder / use.mesh).resolve(), capture["sha256"], capture["bytes"])
            triangles, stats = mesh_measurement(raw, use.mmPerUnit)
        except ValueError as exc:
            raise ValueError(f"{use.sweep}/{use.part} frame {use.frame}: {exc}") from exc
        mesh = {"sha256": capture["sha256"], "bytes": len(raw), "triangles": triangles}

        control = pixel_counts(use.sweep, use.control.frame, use.control.part, use.control.camera)
        counts = {
            camera: pixel_counts(use.sweep, use.frame, use.part, camera) for camera in use.cameras
        }
        expected = use.topology.model_dump() | dict.fromkeys(
            [
                "nonmanifoldEdges",
                "misorientedSharedEdges",
                "degenerateTriangles",
                "intersectingNonincidentPairs",
                "unreferencedVertices",
            ],
            0,
        )
        differences = {
            name: {"expected": count, "actual": stats[name]}
            for name, count in expected.items()
            if stats[name] != count
        }
        if any(use.mode not in count for count in counts.values()):
            raise ValueError(f"Missing {use.mode} visibility capture: {use.sweep}/{use.part}")
        blockers = []
        if not control["default"]:
            blockers.append("positive-control-invisible")
        if not all(count[use.mode] for count in counts.values()):
            blockers.append("target-invisible")
        if differences:
            blockers.append("topology")
        budget = TRIANGLE_BUDGETS[use.budget]
        within_budget = mesh["triangles"] <= budget
        decision = "hold" if blockers else "fast-path"
        if not blockers and (not within_budget or use.economyTarget == 4):
            decision = "lighter-trial"
        rows.append(
            {
                "sweep": use.sweep,
                "part": use.part,
                "frame": use.frame,
                "mesh": mesh,
                "mmPerUnit": use.mmPerUnit,
                "softTriangleLimit": budget,
                "withinSoftBudget": within_budget,
                "topology": stats,
                "topologyDifferences": differences,
                "visibility": {
                    "mode": use.mode,
                    "changedPixels": counts,
                    "pixelDelta": PIXEL_DELTA,
                    "positiveControl": {
                        **use.control.model_dump(),
                        "changedPixels": control["default"],
                    },
                },
                "decision": decision,
                "blockers": blockers,
            }
        )
    return {
        "schemaVersion": 1,
        "visibilitySha256": plan.visibility.sha256,
        "galleryManifest": {"sha256": gallery_digest, "bytes": gallery_bytes},
        "uses": rows,
    }


def cli(argv):
    parser = argparse.ArgumentParser(
        description=__doc__
    )
    parser.add_argument("plan", type=Path, help="JSON plan with exact saved scene inputs")
    args = parser.parse_args(argv)
    try:
        report = preflight(args.plan)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"Mesh preflight input failed: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    if any(use["blockers"] for use in report["uses"]):
        parser.exit(1, "Mesh preflight found held uses. See the JSON report.\n")


if __name__ == "__main__":
    import sys

    cli(sys.argv[1:])
