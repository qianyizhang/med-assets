"""Resolve a package's declared immutable Gallery model from the delivery cache."""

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
from .delivery_catalog import DELIVERY_CACHE, DELIVERY_INDEX, verify_gallery_route


def gallery_claim(repo: Path, name: str) -> dict | None:
    """Read and cross-check an owner's Gallery export claim without opening its bytes."""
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
        and export.get("recovery", {}).get("kind") == "gallery"
    ]
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError(f"Ambiguous Gallery recovery for {name}")
    (export,) = rows
    claim = {"path": name, "sha256": export["sha256"], "bytes": export["bytes"]}
    route = export["recovery"]["route"]
    index = json.loads(repo_file(repo, DELIVERY_INDEX).read_bytes(), object_pairs_hook=unique_keys)
    verify_gallery_route(index, route, name, claim_identity(claim))
    return {**claim, "route": route}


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
    claim = gallery_claim(repo, name)
    if claim is None:
        return repo_file(repo, name)
    identity = claim_identity(claim)
    if pin["sha256"] != identity[0] or pin.get("bytes", identity[1]) != identity[1]:
        raise ValueError(f"Gallery recovery differs from the replay pin: {name}")
    if pointer is not None and pointer != identity:
        raise ValueError(f"Local Gallery pointer differs from the replay pin: {name}")
    cached = repo_file(repo, f"{DELIVERY_CACHE}/{identity[0]}", exists=False)
    if not cached.is_file():
        raise ValueError(
            f"Fetch the exact Gallery control into the delivery cache: {name} ({claim['route']})"
        )
    return verify_payload(cached, claim)
