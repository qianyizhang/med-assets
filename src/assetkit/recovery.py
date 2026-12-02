"""Offline validation of exact recovery for historical AssetKit source paths."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, TypeAdapter, ValidationError

from med_assets.artifacts import claim_identity, repo_file, source_path, unique_keys
from med_assets.collection_members import COLLECTION_ID_PATTERN, collection_members

from .blobs import BlobRef, verify
from .discovery import manifests
from .errors import AssetKitError
from .models import AssetModel

COLLECTIONS = "transport/collection-archives.json"
GALLERY_ROUTE = re.compile(r"/assets/([0-9a-f]{64})/([A-Za-z0-9_.-]+)")


class CollectionRecovery(AssetModel):
    kind: Literal["collection"]
    collection: str = Field(pattern=f"^{COLLECTION_ID_PATTERN}$")
    member: str


class GalleryRecovery(AssetModel):
    kind: Literal["gallery"]
    route: str


_LOCATOR = TypeAdapter(Annotated[CollectionRecovery | GalleryRecovery, Field(discriminator="kind")])


def _json(repo: Path, path: str) -> Any:
    return json.loads(repo_file(repo, path).read_bytes(), object_pairs_hook=unique_keys)


def _members(repo: Path, collection: str) -> dict[str, dict[str, Any]]:
    catalog = _json(repo, COLLECTIONS)
    if not isinstance(catalog, dict):
        raise AssetKitError("Expected a collection archive catalog object")
    entry = catalog.get(collection)
    if entry is None:
        raise AssetKitError(f"Unknown recovery collection: {collection}")
    return collection_members(repo, collection, entry)


def _gallery(repo: Path, route: str, path: str, identity: tuple[str, int]) -> None:
    # Gallery owns the public delivery index and imports the AssetKit registry.
    from .gallery import DELIVERY_INDEX

    match = GALLERY_ROUTE.fullmatch(route)
    if match is None or match[2] in {".", ".."} or match[1] != identity[0]:
        raise AssetKitError(f"Malformed immutable Gallery recovery route for {path}")
    matches = [
        row
        for row in _json(repo, DELIVERY_INDEX)["assets"]
        if row["sha256"] == match[1] and row["name"] == match[2]
    ]
    if len(matches) != 1:
        raise AssetKitError(f"Unknown or ambiguous public Gallery recovery route: {route}")
    entry = matches[0]
    aliases = entry.get("paths", [])
    historical = entry.get("historicalPaths", [])
    if (
        not isinstance(aliases, list)
        or not isinstance(historical, list)
        or path not in [entry.get("path"), *aliases, *historical]
        or claim_identity(entry | {"path": path}) != identity
        or any(entry.get(flag) is True for flag in ("localOnly", "private", "restricted"))
    ):
        raise AssetKitError(f"Gallery recovery differs from the published identity of {path}")


def _observe_source(repo: Path, source: dict[str, Any]) -> BlobRef:
    path = source_path(source["path"])
    identity = claim_identity(source)
    if not isinstance(source.get("license"), str) or not source["license"].strip():
        raise AssetKitError(f"Missing recovery source rights for {path}")
    if identity[1] < 1:
        raise AssetKitError(f"Empty recovery source: {path}")
    try:
        locator = _LOCATOR.validate_python(source["recovery"])
    except ValidationError as exc:
        raise AssetKitError(f"Invalid recovery locator for {path}: {exc}") from exc
    if isinstance(locator, CollectionRecovery):
        if source_path(locator.member) != path:
            raise AssetKitError(f"Recovery member must name the historical source path: {path}")
        member = _members(repo, locator.collection).get(path)
        if member is None or claim_identity(member | {"path": path}) != identity:
            raise AssetKitError(f"Missing or mismatched recovery collection member: {path}")
    else:
        _gallery(repo, locator.route, path, identity)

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


def _check_placement(value: Any, source_rows: set[int]) -> None:
    if isinstance(value, dict):
        if "recovery" in value and id(value) not in source_rows:
            raise AssetKitError("External recovery is allowed only on an asset record source")
        for key, child in value.items():
            if key != "recovery":
                _check_placement(child, source_rows)
    elif isinstance(value, list):
        for child in value:
            _check_placement(child, source_rows)


def record_recoveries(
    repo: Path,
    document: dict[str, Any],
    owner: str,
) -> dict[str, BlobRef]:
    """Validate every locator, including those on a source with no current readers."""
    try:
        sources = document.get("sources")
        rows = (
            [row for row in sources if isinstance(row, dict)] if isinstance(sources, list) else []
        )
        _check_placement(document, {id(row) for row in rows})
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
            recovered[source_id] = _observe_source(repo, row)
        return recovered
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise AssetKitError(f"Invalid source recovery in {owner}: {exc}") from exc


def check_asset_recoveries(repo: Path) -> None:
    """Apply the same source contract in the offline and review gates."""
    repo = repo.resolve()
    for path in manifests(repo, "asset.record.json"):
        owner = path.relative_to(repo).as_posix()
        doc = _json(repo, owner)
        if isinstance(doc, dict):
            record_recoveries(repo, doc, owner)
