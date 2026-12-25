"""Lossless, deterministic, independently decodable members in immutable packs."""

import json
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal

import numpy as np

from med_assets.artifacts import repo_file, source_path, unique_keys


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def planar(data: bytes) -> bytes:
    if len(data) % 4:
        raise ValueError("Expected four-byte samples")
    return np.frombuffer(data, dtype=np.uint8).reshape(-1, 4).T.tobytes()


def shuffle_mesh(raw: bytes) -> bytes:
    if len(raw) < 8:
        raise ValueError("Missing mesh header")
    vertices, faces = map(int, np.frombuffer(raw, dtype="<u4", count=2))
    if not vertices or not faces or len(raw) != 8 + 12 * (vertices + faces):
        raise ValueError("Invalid mesh size")
    start = 8 + 12 * vertices
    indices = np.frombuffer(raw, dtype="<u4", offset=start)
    if np.max(indices) >= vertices:
        raise ValueError("Invalid mesh index")
    delta = np.diff(indices, prepend=np.uint32(0)).astype("<u4").tobytes()
    return raw[:8] + planar(raw[8:start]) + planar(delta)


@dataclass(frozen=True)
class Member:
    name: str
    data: bytes
    codec: Literal["deflate", "planar", "mesh", "xor"] = "deflate"
    base: "Member | None" = None

    def encode(self) -> tuple[bytes, dict]:
        source_path(self.name)
        if not self.data or len(self.data) > 256 * 1024**2:
            raise ValueError(f"Invalid member size: {self.name}")
        record = {"codec": self.codec, "size": len(self.data), "sha256": digest(self.data)}
        raw = self.data
        if self.codec == "xor":
            if self.base is None or len(raw) != len(self.base.data) or self.base.codec != "planar":
                raise ValueError("A delta needs a matching base")
            record["base"] = self.base.name
            raw = np.bitwise_xor(
                np.frombuffer(raw, "u1"), np.frombuffer(self.base.data, "u1")
            ).tobytes()
        elif self.codec == "planar":
            raw = planar(raw)
        elif self.codec == "mesh":
            raw = shuffle_mesh(raw)
        elif self.codec != "deflate":
            raise ValueError("Unknown delivery codec")
        return zlib.compress(raw, 9), record


class PackWriter:
    """Callers select the files and grouping. No discovery of adjacent files."""

    def __init__(self, directory: Path, previous: Path | None = None):
        self.previous = previous
        self.reused = 0
        self.old = {}
        if previous is not None:
            index = json.loads(
                repo_file(previous, "release.json").read_bytes(), object_pairs_hook=unique_keys
            )
            if index.get("version") != 1 or not isinstance(index.get("members"), dict):
                raise ValueError("Invalid prior release")
            self.old = index["members"]
        self.directory = directory
        directory.mkdir()
        self.members: dict[str, dict] = {}
        self.packs: dict[str, int] = {}

    def _reuse(self, items: list[Member]) -> bool:
        """Reuse only a complete ordered group, including the exact XOR base identity."""
        if self.previous is None or not items:
            return False
        entries = {}
        pin = None
        offset = 0
        for item in items:
            record = self.old.get(item.name)
            if not isinstance(record, dict):
                return False
            if pin is None:
                pin = record.get("pack")
            if (
                record.get("pack") != pin
                or record.get("offset") != offset
                or record.get("size") != len(item.data)
                or record.get("sha256") != digest(item.data)
                or record.get("codec") != item.codec
                or record.get("base") != (item.base.name if item.base else None)
            ):
                return False
            if item.base and self.old.get(item.base.name, {}).get("sha256") != digest(
                item.base.data
            ):
                return False
            length = record.get("length")
            if type(length) is not int or length <= 0:
                raise ValueError("Invalid prior pack length")
            offset += length
            entries[item.name] = record
        if (
            not isinstance(pin, str)
            or len(pin) != 64
            or not all(c in "0123456789abcdef" for c in pin)
        ):
            raise ValueError("Invalid prior pack name")
        body = repo_file(self.previous, f"packs/{pin}.bin").read_bytes()
        if digest(body) != pin:
            raise ValueError("Changed prior pack")
        if len(body) != offset:
            return False
        (self.directory / f"{pin}.bin").write_bytes(body)
        self.packs[pin] = len(body)
        self.members.update(entries)
        self.reused += 1
        return True

    def add_pack(self, members: Iterable[Member]) -> None:
        items = sorted(members, key=lambda m: m.name)
        if len({m.name for m in items}) != len(items):
            raise ValueError("Duplicate member")
        for item in items:
            source_path(item.name)
            if item.name in self.members:
                raise ValueError(f"Duplicate member: {item.name}")
            if item.base is not None:
                base = self.members.get(item.base.name)
                if (
                    not base
                    or base["sha256"] != digest(item.base.data)
                    or base["codec"] != "planar"
                ):
                    raise ValueError("Write the exact base pack first")
        if self._reuse(items):
            return
        body = bytearray()
        entries = {}
        for item in items:
            compressed, record = item.encode()
            entries[item.name] = dict(record, offset=len(body), length=len(compressed))
            body.extend(compressed)
        if not entries or len(body) > 128 * 1024**2:
            raise ValueError("Empty or oversized pack")
        pin = sha256(body).hexdigest()
        if pin not in self.packs:
            (self.directory / f"{pin}.bin").write_bytes(body)
            self.packs[pin] = len(body)
        self.members.update({name: dict(row, pack=pin) for name, row in entries.items()})

    def manifest(self) -> bytes:
        return canonical({"version": 1, "packs": self.packs, "members": self.members})
