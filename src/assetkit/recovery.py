"""Offline validation of exact recovery for historical AssetKit source paths."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, TypeAdapter, ValidationError

from med_assets.artifacts import claim_identity, repo_file, source_path, unique_keys
from med_assets.collection_members import COLLECTION_ID_PATTERN, collection_members
from med_assets.delivery_catalog import DELIVERY_INDEX, gallery_filename, verify_gallery_route
from med_assets.teaching_archive import teaching_archive_member

from .blobs import BlobRef, verify
from .discovery import manifests
from .errors import AssetKitError
from .models import AssetModel
from .package_records import PackagePaths, record_assets

COLLECTIONS = "transport/collection-archives.json"


class CollectionRecovery(AssetModel):
    kind: Literal["collection"]
    collection: str = Field(pattern=f"^{COLLECTION_ID_PATTERN}$")
    member: str


class GalleryRecovery(AssetModel):
    kind: Literal["gallery"]
    route: str


type RecoveryLocator = CollectionRecovery | GalleryRecovery

_LOCATOR = TypeAdapter(Annotated[CollectionRecovery | GalleryRecovery, Field(discriminator="kind")])


def parse_recovery(raw: object, context: str, *, sha256: str) -> RecoveryLocator:
    """Check immutable locator shape without consulting either recovery catalog."""
    try:
        locator = _LOCATOR.validate_python(raw)
        if isinstance(locator, CollectionRecovery):
            source_path(locator.member)
        else:
            gallery_filename(locator.route, sha256)
    except (ValidationError, ValueError) as exc:
        raise AssetKitError(f"Invalid recovery locator for {context}: {exc}") from exc
    return locator


def _json(repo: Path, path: str) -> Any:
    return json.loads(repo_file(repo, path).read_bytes(), object_pairs_hook=unique_keys)


def _member(repo: Path, collection: str, name: str) -> dict[str, Any] | None:
    catalog = _json(repo, COLLECTIONS)
    if not isinstance(catalog, dict):
        raise AssetKitError("Expected a collection archive catalog object")
    entry = catalog.get(collection)
    if entry is None:
        raise AssetKitError(f"Unknown recovery collection: {collection}")
    if "checksumList" in entry:
        return teaching_archive_member(repo, collection, entry, name)
    return collection_members(repo, collection, entry).get(name)


def _gallery(repo: Path, route: str, path: str, identity: tuple[str, int]) -> None:
    try:
        verify_gallery_route(_json(repo, DELIVERY_INDEX), route, path, identity)
    except ValueError as exc:
        raise AssetKitError(str(exc)) from exc


def _observe_source(
    repo: Path, source: dict[str, Any], *, paths: PackagePaths, declaration_only: bool
) -> BlobRef | None:
    raw_path = source.get("path")
    path = paths.member(raw_path) if raw_path is not None else None
    context = path or str(source["sourceId"])
    identity = claim_identity(source | {"path": context})
    if not isinstance(source.get("license"), str) or not source["license"].strip():
        raise AssetKitError(f"Missing recovery source rights for {context}")
    if identity[1] < 1:
        raise AssetKitError(f"Empty recovery source: {context}")
    locator = parse_recovery(source["recovery"], context, sha256=identity[0])
    if declaration_only:
        return None
    check_export_recovery(repo, locator, context, identity)
    return _observe_recoverable(repo, locator, path, identity)


def observe_export_recovery(
    repo: Path, locator: RecoveryLocator, context: str, path: str | None, identity: tuple[str, int]
) -> BlobRef:
    """Observe a referenced export against its catalog and any available local bytes."""
    check_export_recovery(repo, locator, context, identity)
    return _observe_recoverable(repo, locator, path, identity)


def _observe_recoverable(
    repo: Path, locator: RecoveryLocator, path: str | None, identity: tuple[str, int]
) -> BlobRef:
    if path is None:
        historical = locator.member if isinstance(locator, CollectionRecovery) else locator.route
        return BlobRef(path=historical, status="recoverable", sha256=identity[0], bytes=identity[1])
    repo_file(repo, path, exists=False)
    observed = verify(repo, path, *identity)
    if observed.status == "missing":
        digest, size = identity
        return BlobRef(path=path, status="recoverable", sha256=digest, bytes=size)
    if observed.status not in {"verified", "pointer-match"}:
        raise AssetKitError(
            f"Local recovery source differs from its identity: {path} ({observed.status})"
        )
    return observed


def _check_placement(value: Any, allowed_rows: set[int]) -> None:
    if isinstance(value, dict):
        if "recovery" in value and id(value) not in allowed_rows:
            raise AssetKitError(
                "External recovery is allowed only on an asset record source or a v2 export"
            )
        for key, child in value.items():
            if key != "recovery":
                _check_placement(child, allowed_rows)
    elif isinstance(value, list):
        for child in value:
            _check_placement(child, allowed_rows)


def check_export_recovery(
    repo: Path, locator: RecoveryLocator, context: str, identity: tuple[str, int]
) -> None:
    if isinstance(locator, CollectionRecovery):
        member = _member(repo, locator.collection, locator.member)
        if member is None or claim_identity(member | {"path": locator.member}) != identity:
            raise AssetKitError(f"Missing or mismatched recovery collection member for {context}")
    else:
        _gallery(repo, locator.route, context, identity)


def record_recoveries(
    repo: Path,
    document: dict[str, Any],
    owner: str,
    *,
    paths: PackagePaths,
    declaration_only: bool = False,
) -> dict[str, BlobRef]:
    """Validate every locator, including those on a source with no current readers."""
    try:
        sources = document.get("sources")
        rows = (
            [row for row in sources if isinstance(row, dict)] if isinstance(sources, list) else []
        )
        export_rows = [
            exp
            for rev in document.get("revisions", [])
            if isinstance(rev, dict)
            for exp in rev.get("exports", [])
            if isinstance(exp, dict)
        ] + [exp for exp in document.get("exports", []) if isinstance(exp, dict)]
        _check_placement(document, {id(row) for row in (*rows, *export_rows)})
        for row in export_rows:
            if "recovery" not in row:
                continue
            context = f"{document['assetId']}:{row.get('id')} in {owner}"
            identity = claim_identity(row | {"path": context})
            locator = parse_recovery(row["recovery"], context, sha256=identity[0])
            if not declaration_only:
                check_export_recovery(repo, locator, context, identity)
        recovered = {}
        for row in rows:
            if "recovery" not in row:
                continue
            source_id = row.get("sourceId")
            if (
                not isinstance(source_id, str)
                or not source_id.strip()
                or sum(candidate.get("sourceId") == source_id for candidate in rows) != 1
            ):
                raise AssetKitError("Recovery requires a unique sourceId")
            observed = _observe_source(repo, row, paths=paths, declaration_only=declaration_only)
            if observed is not None:
                recovered[source_id] = observed
        return recovered
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise AssetKitError(f"Invalid source recovery in {owner}: {exc}") from exc


def check_asset_recoveries(repo: Path) -> None:
    """Apply the same source contract in the offline and review gates."""
    repo = repo.resolve()
    records = manifests(repo, "asset.record.json")
    owners = frozenset(path.parent for path in records)
    for path in records:
        owner = path.relative_to(repo).as_posix()
        doc = _json(repo, owner)
        _, assets = record_assets(doc, owner)
        paths = PackagePaths(repo, path.parent, owners)
        for asset in assets:
            record_recoveries(repo, asset, owner, paths=paths)
