"""Expose verified package locators to repository-side recipe and witness scripts."""

from __future__ import annotations

import json
from pathlib import Path

from med_assets.artifacts import unique_keys

from .errors import AssetKitError
from .package_records import RECORD, PackagePaths, record_assets
from .registry import AssetRegistry, ExportRef, ref_byte_pin


def load_recipe_asset(
    record: Path, *, asset_id: str | None = None, repo: Path | None = None
) -> dict:
    """Read one lineage and give its recipe checkout-relative paths for file I/O."""
    record = record.resolve()
    if record.name != RECORD:
        raise AssetKitError(f"Expected {RECORD}, got {record}")
    document = json.loads(record.read_bytes(), object_pairs_hook=unique_keys)
    version, rows = record_assets(document, record)
    matches = [row for row in rows if asset_id is None or row["assetId"] == asset_id]
    if len(matches) != 1:
        raise AssetKitError(f"Select one asset in {record}: {asset_id!r}")
    asset = matches[0]
    if version == 1:
        return asset
    if repo is None:
        repo = next((p for p in record.parents if (p / "pyproject.toml").is_file()), None)
        if repo is None:
            raise AssetKitError(f"Supply the repository root for {record}")
    repo = repo.resolve()
    paths = PackagePaths(repo, record.parent, frozenset())
    paths.validate(asset)
    registry = None
    for source in asset.get("sources", []):
        if "ref" in source:
            if registry is None:
                registry = AssetRegistry.discover(repo)
            ref = ExportRef.from_json(source["ref"], context=asset["assetId"])
            target = registry.require_export(ref, expected=ref_byte_pin(source, ref.key))
            if target.local_path:
                source["path"] = target.local_path.relative_to(repo).as_posix()
            provider = registry.get(ref.asset)
            assert provider is not None  # require_export checked the owner
            source["record"] = provider.source_manifest
        elif "path" in source:
            source["path"] = paths.member(source["path"])
        for evidence in source.get("evidence", []):
            evidence["path"] = paths.member(evidence["path"])
    for revision in asset["revisions"]:
        for export in revision["exports"]:
            if "localPath" in export:
                export["path"] = paths.relative(export["localPath"])
    return asset


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    print(json.dumps(load_recipe_asset(args.record)))
