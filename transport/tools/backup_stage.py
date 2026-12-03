"""Track original archive member names and install their exact local payloads."""

import ctypes
import errno
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import (
    claim_identity,
    install_verified,
    repo_file,
    unique_keys,
    verify_payload,
)
from med_assets.governance import encode_ledger, sync_directory, write_atomic

LEDGER = "transport/backup-stage.json"
BLOBS = Path(".local/recovery/backup-stage/blobs")
COMMIT = re.compile(r"[a-f0-9]{40}(?:[a-f0-9]{24})?")
FIELDS = {"path", "sha256", "bytes", "sourceCommit", "batch", "reason", "rights", "inDeliveryIndex"}


def text_field(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class StageLedger:
    raw: bytes
    entries: list[dict]

    @property
    def sha256(self) -> str:
        return sha256(self.raw).hexdigest()


def read(root: Path) -> StageLedger:
    raw = repo_file(root, LEDGER).read_bytes()
    document = json.loads(raw, object_pairs_hook=unique_keys)
    if (not isinstance(document, dict) or document.keys() != {"schemaVersion", "entries"}
            or type(document["schemaVersion"]) is not int or document["schemaVersion"] != 1
            or not isinstance(document["entries"], list)):
        raise ValueError("Expected a version 1 backup-stage ledger with an entries array")
    sizes = {}
    previous = ""
    for entry in document["entries"]:
        if not isinstance(entry, dict) or entry.keys() != FIELDS or not text_field(entry["path"]):
            raise ValueError("Invalid backup-stage entry fields")
        name = entry["path"]
        if name <= previous:
            raise ValueError(f"Backup-stage paths must be distinct and sorted: {name}")
        previous = name
        digest, size = claim_identity(entry)
        if sizes.setdefault(digest, size) != size:
            raise ValueError(f"Conflicting sizes for staged digest {digest}")
        if (not text_field(entry["sourceCommit"]) or not COMMIT.fullmatch(entry["sourceCommit"])
                or not text_field(entry["batch"]) or not text_field(entry["reason"])
                or type(entry["inDeliveryIndex"]) is not bool):
            raise ValueError(f"Invalid backup-stage metadata: {name}")
        rights = entry["rights"]
        if not isinstance(rights, dict) or not (
            (rights.keys() == {"kind", "note"} and rights["kind"] == "note" and text_field(rights["note"]))
            or (rights.keys() == {"kind", "path", "sha256", "bytes"} and rights["kind"] == "file"
                and text_field(rights["path"]) and claim_identity(rights)[1] > 0)
        ):
            raise ValueError(f"Invalid public rights evidence for staged member: {name}")
    return StageLedger(raw, document["entries"])


def write(root: Path, entries: list[dict]) -> None:
    path = repo_file(root, LEDGER)
    write_atomic(path, encode_ledger({"schemaVersion": 1, "entries": entries}, "entries"))


def unique_blobs(entries: list[dict]) -> dict[str, dict]:
    return {entry["sha256"]: entry for entry in entries}


def blob_name(entry: dict) -> str:
    return (BLOBS / entry["sha256"]).as_posix()


def verify_blobs(root: Path, entries: list[dict]) -> None:
    for entry in unique_blobs(entries).values():
        verify_payload(repo_file(root, blob_name(entry)), entry)


def clone_file(source: Path, target: Path) -> bool:
    if sys.platform != "darwin":
        return False
    clonefile = ctypes.CDLL(None, use_errno=True).clonefile
    clonefile.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int)
    clonefile.restype = ctypes.c_int
    # CLONE_NOFOLLOW_ANY covers the source and parent path components.
    if clonefile(os.fsencode(source), os.fsencode(target), 0x0008) == 0:
        return True
    code = ctypes.get_errno()
    if code in {errno.EXDEV, errno.ENOSYS, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EINVAL}:
        return False
    raise OSError(code, os.strerror(code), str(target))


def install_blob(root: Path, entry: dict) -> None:
    target = repo_file(root, blob_name(entry), exists=False)
    if target.exists():
        verify_payload(target, entry)
    else:
        source = repo_file(root, entry["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".stage-", dir=target.parent) as scratch:
            staged = Path(scratch) / "payload"
            if not clone_file(source, staged):
                with source.open("rb") as original, staged.open("xb") as copy:
                    shutil.copyfileobj(original, copy)
            with staged.open("rb") as stream:
                os.fsync(stream.fileno())
            install_verified(staged, target, entry)
            verify_payload(target, entry)
    for directory in (target.parent, *tuple(target.parent.parents)[:3]):
        sync_directory(directory)
