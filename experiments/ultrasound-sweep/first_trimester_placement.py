"""Bind the exact first-normal ellipsoid exports to another first-trimester acquisition."""

import numpy as np
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM

from assetkit.registry import AssetRegistry, ExportRef, ref_byte_pin
from med_assets.artifacts import verify_bytes

SOURCE_ASSET = "anatomy:authored:pregnancy-first-normal-worked"


def place_ellipsoid(repo, record, donor_export, center_mm, radii_mm):
    """Verify a complete, oriented shape and return its exact donor and translation."""
    (claim,) = [
        row
        for row in record["sources"]
        if row.get("ref") == {"asset": SOURCE_ASSET, "revision": "r01", "export": donor_export}
    ]
    ref = ExportRef.from_json(claim["ref"], context=record["assetId"])
    registry = AssetRegistry.load_records(repo, [claim["record"]])
    donor = registry.require_export(ref, expected=ref_byte_pin(claim, ref.key))
    frame = record["revisions"][0]["frame"]
    if (
        donor.frame is None
        or donor.frame.convention != frame["convention"]
        or donor.frame.case != "authored-pregnancy-12-weeks"
        or frame["case"] not in {"authored-pregnancy-12-weeks", "pregnancy-first-abnormal"}
        or donor.frame.units != frame["units"]
        or list(donor.frame.axes) != frame["axes"]
        or donor.frame.millimetres_per_unit != VOXEL_MM
        or frame["millimetresPerUnit"] != VOXEL_MM
    ):
        raise ValueError(f"Unexpected first-trimester physical frame for {ref.key}")
    path = repo / claim["path"]
    vertices, faces = decode_mesh(verify_bytes(path.read_bytes(), claim), path)
    points_mm = vertices.astype(float) * VOXEL_MM
    origin_mm = (points_mm.max(axis=0) + points_mm.min(axis=0)) / 2
    translation_mm = np.asarray(center_mm) - origin_mm
    placed_mm = points_mm + translation_mm

    reference = trimesh.creation.icosphere(subdivisions=3)
    reference.vertices = np.asarray(center_mm) + reference.vertices * radii_mm
    if not np.array_equal(faces, reference.faces) or (
        np.linalg.norm(placed_mm - reference.vertices, axis=1).max() > 0.00001
    ):
        raise ValueError(
            f"The exact first-normal {donor_export} cannot preserve the authored shape"
        )
    transform = np.eye(4)
    transform[:3, 3] = translation_mm / VOXEL_MM
    return claim, transform.tolist(), placed_mm, faces
