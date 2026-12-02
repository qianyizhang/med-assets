"""Serialize governance ledgers with one line per entry and stable mapping order."""

import json
import os
from collections.abc import Mapping
from pathlib import Path
from tempfile import NamedTemporaryFile


def _literal(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _entries(value: object) -> str:
    if isinstance(value, list):
        rows = [_literal(record) for record in value]
        return "[\n    " + ",\n    ".join(rows) + "\n  ]" if rows else "[]"
    if isinstance(value, dict):
        rows = [f"{_literal(key)}: {_literal(record)}" for key, record in sorted(value.items())]
        return "{\n    " + ",\n    ".join(rows) + "\n  }" if rows else "{}"
    raise ValueError("Expected ledger entries to be an array or a mapping")


def encode_ledger(document: Mapping[str, object], entries_key: str) -> str:
    """Preserve array order and sort object keys, including inside each entry."""
    if entries_key not in document:
        raise ValueError(f"Missing ledger entries: {entries_key}")
    fields = [
        f"  {_literal(key)}: " + (_entries(value) if key == entries_key else _literal(value))
        for key, value in sorted(document.items())
    ]
    return "{\n" + ",\n".join(fields) + "\n}\n"


def sync_directory(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_atomic(path: Path, content: str) -> None:
    """Replace a governance file from a flushed temporary file on the same volume."""
    with NamedTemporaryFile(dir=path.parent, prefix=".governance-stage-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
            os.fchmod(stream.fileno(), mode)
            stream.write(content.encode())
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temporary, path)
            sync_directory(path.parent)
        finally:
            temporary.unlink(missing_ok=True)
