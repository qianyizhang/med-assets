"""Read pinned ultrasound review archives and materialize them from a local restore."""

import json
from dataclasses import dataclass
from pathlib import Path

from ..artifacts import (
    POINTER_PREFIX,
    declared_identity,
    install_verified_bytes,
    repo_file,
    unique_keys,
    verify_payload,
)
from ..collection_members import collection_members

COLLECTIONS = "transport/collection-archives.json"
REVIEW_ROOT = "experiments/ultrasound-sweep/development/asset-reviews"
REVIEW_CACHE = ".artifacts/ultrasound-review-cache"
REVIEW_ROLE = "ultrasound-review"


def is_review_archive(entry):
    return entry.get("role") == REVIEW_ROLE


def review_image_owner(name):
    path = Path(name)
    if not path.is_relative_to(REVIEW_ROOT) or path.suffix not in {".webp", ".png", ".jpg", ".jpeg"}:
        return None
    parts = path.relative_to(REVIEW_ROOT).parts
    if len(parts) >= 2:
        return Path(REVIEW_ROOT, parts[0])
    return None


def review_archive_members(repo, collection, entry):
    """Validate the manifest and restrict mountable review witnesses to images."""
    claims = {}
    for name, record in collection_members(repo, collection, entry).items():
        owner = review_image_owner(name)
        if owner is None:
            raise ValueError(f"Outside the archived review image scope: {name}")
        claims[repo / name] = record | {"path": name}
    return claims


@dataclass(frozen=True)
class ReviewArchives:
    repo: Path
    members: dict[Path, tuple[str, dict]]

    @classmethod
    def read(cls, repo):
        repo = repo.resolve()
        catalog = repo_file(repo, COLLECTIONS, exists=False)
        members = {}
        if catalog.exists():
            for collection, entry in json.loads(
                catalog.read_bytes(), object_pairs_hook=unique_keys
            ).items():
                if not is_review_archive(entry):
                    continue
                for path, claim in review_archive_members(repo, collection, entry).items():
                    if path in members:
                        raise ValueError(f"Duplicate archived review witness: {claim['path']}")
                    members[path] = (collection, claim)
        return cls(repo, members)

    def digest(self, path, expected, size=None):
        member = self.members.get(path)
        if member is None or member[1]["sha256"] != expected or (
            size is not None and member[1]["bytes"] != size
        ):
            raise ValueError(f"Missing or unpinned archived review witness: {path}")
        return member[1]["sha256"]

    def figure_identity(self, name, expected):
        """Use the pinned size for an absent figure. Local bytes still have to match."""
        path = repo_file(self.repo, name, exists=False)
        if not path.exists():
            return self.digest(path, expected), self.members[path][1]["bytes"]
        digest, size = declared_identity(self.repo, name)
        if digest != expected:
            raise ValueError(f"Changed Library figure: {name}")
        if path in self.members:
            self.digest(path, digest, size)
        return digest, size

    def materialize(self, folder, stage, evidence):
        """Only current package bindings may request bytes from an immutable archive."""
        cache = self.repo / REVIEW_CACHE
        for name, expected in evidence.items():
            path = repo_file(folder, name, exists=False)
            if path not in self.members:
                continue
            collection, claim = self.members[path]
            self.digest(path, expected)
            target = repo_file(stage, name, exists=False)
            if target.exists():
                verify_payload(target, claim)
                continue
            if cache != cache.resolve():
                raise ValueError(f"Linked review cache: {cache}")
            source = repo_file(cache, claim["path"], exists=False)
            if not source.exists():
                raise ValueError(f"Restore archived review collection {collection} to {cache}")
            with source.open("rb") as stream:
                raw = stream.read(max(claim["bytes"] + 1, len(POINTER_PREFIX)))
            if raw.startswith(POINTER_PREFIX):
                raise ValueError(f"Unhydrated archived review witness: {source}")
            target.parent.mkdir(parents=True, exist_ok=True)
            install_verified_bytes(raw, target, claim)
