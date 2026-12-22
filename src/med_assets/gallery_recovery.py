"""Resolve pinned model inputs from a package or Gallery admission."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

from .artifacts import (
    POINTER_PREFIX,
    claim_identity,
    parse_pointer,
    repo_file,
    source_path,
    unique_keys,
    verify_payload,
)
from .collection_members import collection_members
from .delivery_catalog import ADMISSION, DELIVERY_CACHE, DELIVERY_INDEX, verify_gallery_route


def _package_claim(repo: Path, name: str) -> dict | None:
    """Check the package export against its declared delivery or archive identity."""
    relative = PurePosixPath(source_path(name))
    for owner in relative.parents:
        record_path = repo_file(repo, str(owner / "asset.record.json"), exists=False)
        if record_path.is_file():
            break
    else:
        return None
    record = json.loads(record_path.read_bytes(), object_pairs_hook=unique_keys)
    if record.get("schemaVersion") != 2:
        return None
    rows = [
        export
        for asset in record["assets"]
        for revision in asset.get("revisions", [])
        for export in revision["exports"]
        if export.get("localPath") == relative.relative_to(owner).as_posix()
        and "recovery" in export
    ]
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError(f"Ambiguous package recovery for {name}")
    (export,) = rows
    claim = {"path": name, "sha256": export["sha256"], "bytes": export["bytes"]}
    locator = export["recovery"]
    if locator["kind"] == "collection":
        return _collection_claim(repo, name, claim, locator["collection"], locator["member"])
    if locator["kind"] != "gallery":
        raise ValueError(f"Unsupported recovery for {name}")
    route = locator["route"]
    index = json.loads(repo_file(repo, DELIVERY_INDEX).read_bytes(), object_pairs_hook=unique_keys)
    verify_gallery_route(index, route, name, claim_identity(claim))
    return {**claim, "route": route}


def gallery_claim(repo: Path, name: str) -> dict | None:
    claim = _package_claim(repo, name)
    return claim if claim and "route" in claim else None


def archived_model(repo: Path, name: str, row: dict | None = None) -> dict | None:
    """Only a declared historical model with a matching archive member can be absent."""
    if not name.endswith(".glb"):
        return None
    if row is None:
        admission = repo_file(repo, ADMISSION, exists=False)
        if not admission.exists():
            return None
        row = json.loads(admission.read_bytes(), object_pairs_hook=unique_keys)["paths"].get(name, {})
    disposition = row.get("disposition", {})
    collection = disposition.get("collection")
    if collection is None:
        return None
    if disposition["kind"] not in {"replay-only", "historical"}:
        raise ValueError(f"Invalid archived model disposition: {name}")
    return _collection_claim(repo, name, row, collection, name)


def _collection_claim(repo: Path, name: str, row: dict, collection: str, member_path: str) -> dict:
    catalog = repo_file(repo, "transport/collection-archives.json")
    entry = json.loads(catalog.read_bytes(), object_pairs_hook=unique_keys).get(collection)
    if entry is None:
        raise ValueError(f"Unknown model archive: {collection}")
    member = collection_members(repo, collection, entry).get(source_path(member_path))
    if member is None or claim_identity(member | {"path": name}) != claim_identity(row | {"path": name}):
        raise ValueError(f"Archive differs from the declared model: {name}")
    return {"path": name, "collection": collection, "sha256": member["sha256"], "bytes": member["bytes"]}


def replay_claim(repo: Path, name: str) -> dict | None:
    return _package_claim(repo, name) or archived_model(repo, name)


def replay_input(repo: Path, pin: dict) -> Path:
    """Resolve a logical input path without fetching or overwriting local files."""
    name = pin["path"]
    source = repo_file(repo, name, exists=False)
    pointer = None
    if source.exists():
        with source.open("rb") as stream:
            if stream.read(len(POINTER_PREFIX)) != POINTER_PREFIX:
                return source
            stream.seek(0)
            pointer = parse_pointer(stream.read(1025))
    claim = replay_claim(repo, name)
    if claim is None:
        return repo_file(repo, name)
    identity = claim_identity(claim)
    if pin["sha256"] != identity[0] or pin.get("bytes", identity[1]) != identity[1]:
        raise ValueError(f"Gallery recovery differs from the replay pin: {name}")
    if pointer is not None and pointer != identity:
        raise ValueError(f"Local Gallery pointer differs from the replay pin: {name}")
    if "collection" in claim:
        raise ValueError(f"Restore {claim['collection']} with transport/tools/restore_collection.py for {name}")
    cached = repo_file(repo, f"{DELIVERY_CACHE}/{identity[0]}", exists=False)
    if not cached.is_file():
        raise ValueError(
            f"Fetch the exact Gallery control into the delivery cache: {name} ({claim['route']})"
        )
    return verify_payload(cached, claim)
