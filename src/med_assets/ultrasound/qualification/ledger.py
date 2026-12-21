"""Stable serialization shared by local capture and decision records."""

import hashlib
import json
from typing import Any

from med_assets.artifacts import unique_keys

type Row = dict[str, Any]


def encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: object) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else encode(value)).hexdigest()


def read(raw: bytes) -> Row:
    return json.loads(raw, object_pairs_hook=unique_keys)
