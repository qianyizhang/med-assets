"""Index Film Studio's pinned working set and verify the portable handoff."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
import zlib
from collections.abc import Iterator
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError

from med_assets.artifacts import unique_keys

from .blobs import read_verified, safe_path
from .delivery import Consumer, Pin
from .errors import AssetKitError
from .models import AssetModel
from .registry import AssetRegistry, BytePin, ExportRef

SELECTION = "lessons/bio-os/selection.json"
LOCK = "journeys/source/assets/med-assets.lock.json"
PREPARED = "journeys/source/assets/prepared/"
DISPLAY = re.compile(re.escape(PREPARED) + r"[a-zA-Z0-9_-]+\.(?:json|mjs)")
RECIPE = re.compile(
    r"(?:scripts|journeys/source/(?:rbc|assets)|collections/what-is-life/crystal)/[a-zA-Z0-9_-]+\.(?:py|mjs)"
)


class Payload(AssetModel):
    sha256: str = Field(pattern="^[0-9a-f]{64}$")
    bytes: int = Field(gt=0, strict=True)


class Input(Payload):
    ref: ExportRef
    target: str
    stage: Literal["display", "recipe"]
    unpacked: Payload | None = None


class Selection(AssetModel):
    schema_version: Literal[1]
    inputs: tuple[Input, ...] = Field(min_length=1)


def selection(repo: Path, registry: AssetRegistry) -> tuple[bytes, tuple[Input, ...]]:
    raw = safe_path(repo, SELECTION).read_bytes()
    try:
        doc = json.loads(raw, object_pairs_hook=unique_keys)
        if not isinstance(doc, dict) or type(doc.get("schemaVersion")) is not int:
            raise ValueError("Expected integer schemaVersion")
        entries = Selection.model_validate(doc).inputs
    except (ValidationError, ValueError) as exc:
        raise AssetKitError(f"Invalid {SELECTION}: {exc}") from exc
    targets: set[str] = set()
    uses = set()
    for entry in entries:
        name = entry.target
        if entry.stage == "recipe":
            if not RECIPE.fullmatch(name):
                raise AssetKitError(f"Invalid Bio OS preparation reader: {name}")
        else:
            if not DISPLAY.fullmatch(name) or name.casefold() in targets:
                raise AssetKitError(f"Invalid or duplicate prepared file: {name}")
            targets.add(name.casefold())
        if (name, entry.ref.key) in uses:
            raise AssetKitError(f"Duplicate Bio OS dependency: {name} / {entry.ref.key}")
        uses.add((name, entry.ref.key))
        bound = registry.require_export(entry.ref, expected=BytePin(entry.sha256, entry.bytes))
        compressed = bool(bound.local_path and bound.local_path.name.endswith(".json.gz"))
        if "unpacked" in entry.model_fields_set and entry.unpacked is None:
            raise AssetKitError(f"Empty unpacked Bio OS binding: {name}")
        if (entry.unpacked is not None) != (entry.stage == "display" and compressed) or (
            entry.unpacked and not name.endswith(".json")
        ):
            raise AssetKitError(f"Invalid unpacked Bio OS binding: {name}")
    if not targets:
        raise AssetKitError("No prepared Bio OS models selected")
    return raw, entries


def bio_os_consumers(repo: Path, registry: AssetRegistry | None) -> Iterator[Consumer]:
    if not (repo / SELECTION).exists():
        return
    registry = registry or AssetRegistry.discover(repo)
    _, entries = selection(repo, registry)
    by_file: dict[str, list[Pin]] = {}
    for entry in entries:
        ref = entry.ref
        by_file.setdefault(entry.target, []).append(
            Pin(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                sha256=entry.sha256,
                stage=entry.stage,
            )
        )
    for target, pins in by_file.items():
        yield Consumer(
            id=f"bio-os:{target}",
            title=f"Bio OS · {target}",
            kind="scene",
            owner_path=SELECTION,
            pins=tuple(pins),
        )


def _unpack(entry: Input, data: bytes) -> bytes:
    if entry.unpacked is None:
        return data
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            decoded = stream.read(entry.unpacked.bytes + 1)
    except (OSError, EOFError, zlib.error) as exc:
        raise AssetKitError(f"Invalid compressed model: {entry.target}") from exc
    if (
        len(decoded) != entry.unpacked.bytes
        or hashlib.sha256(decoded).hexdigest() != entry.unpacked.sha256
    ):
        raise AssetKitError(f"Changed unpacked Bio OS model: {entry.target}")
    return decoded


def handoff(repo: Path, *, stage: Path | None = None, check: Path | None = None) -> int:
    """Validate all materialized inputs before creating a new directory."""
    if stage is not None and check is not None:
        raise ValueError("Choose one handoff operation")
    registry = AssetRegistry.discover(repo)
    raw, entries = selection(repo, registry)
    files = {LOCK: raw}
    for entry in entries:
        bound = registry.require_export(entry.ref)
        if bound.local_path is None:
            raise AssetKitError(f"Restore {entry.ref.key} before handoff")
        data = read_verified(
            repo, bound.local_path.relative_to(repo).as_posix(), entry.sha256, entry.bytes
        )
        if entry.stage == "display":
            files[entry.target] = _unpack(entry, data)
        elif check is not None and not safe_path(check, entry.target).is_file():
            raise AssetKitError(f"Missing Bio OS preparation reader: {entry.target}")
    if stage is not None:
        stage.mkdir()
        for path, data in files.items():
            target = safe_path(stage, path)
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as stream:
                stream.write(data)
    if check is not None:
        directory = safe_path(check, PREPARED)
        if not directory.is_dir() or {
            p.name for p in directory.iterdir() if p.name != ".DS_Store"
        } != {Path(p).name for p in files if p != LOCK}:
            raise AssetKitError("Missing or unpinned prepared files in Bio OS")
        for path, data in files.items():
            target = safe_path(check, path)
            if not target.is_file() or target.read_bytes() != data:
                raise AssetKitError(f"Stale or missing Bio OS input: {path}")
    return len(files) - 1
