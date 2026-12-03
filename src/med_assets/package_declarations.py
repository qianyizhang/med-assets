"""Dependency-free package envelope validation for installed tools and Blender."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def package_assets(document: object, context: Path | str) -> tuple[int, list[dict[str, Any]]]:
    if (
        not isinstance(document, dict)
        or type(document.get("schemaVersion")) is not int
        or document["schemaVersion"] != 2
    ):
        raise ValueError(f"AssetKit package requires explicit schemaVersion 2 in {context}")
    assets = document.get("assets")
    if "assetId" in document or not isinstance(assets, list) or not assets:
        raise ValueError(
            f"Schema v2 requires nonempty assets and forbids top-level assetId in {context}"
        )
    if "recovery" in document:
        raise ValueError(
            f"Recovery belongs on a source or export, outside the package envelope in {context}"
        )
    for asset in assets:
        asset_id = asset.get("assetId") if isinstance(asset, dict) else None
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ValueError(f"Missing assetId in package record: {context}")
    return 2, assets


def single_asset(path: Path) -> dict:
    """Read the only asset in a single-lineage package used by an owning recipe."""
    _, rows = package_assets(json.loads(path.read_bytes()), path)
    if len(rows) != 1:
        raise ValueError(f"Recipe requires a single-asset package in {path}")
    return rows[0]
