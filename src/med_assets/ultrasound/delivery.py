"""Verify the Gallery transport against the immutable Worked catalog."""

import json

from ..artifacts import repo_file, unique_keys
from .catalog import verify_worked_files
from .player import file_claims_sha256

LOCK = "sites/anatomy-gallery/worked-delivery.lock.json"


def _delivery_resource(path):
    return path.startswith("worked/mesh-delivery/") or (
        path.startswith("worked/") and path.endswith(".delivery.mjs")
    )


def has_worked_delivery(files):
    return any(_delivery_resource(path) for path in files)


def verify_worked_release(repo, catalog, files):
    """Only an exact, independently pinned delivery can stand in for its issued sweep pages."""
    if not has_worked_delivery(files):
        verify_worked_files(catalog, files)
        return

    lock = json.loads(repo_file(repo, LOCK).read_bytes(), object_pairs_hook=unique_keys)
    originals = {}
    for digest, item in catalog["objects"].items():
        for name in item["paths"]:
            path = "worked/" + name
            if name.endswith("-sweep.html") and path in files and files[path]["sha256"] != digest:
                originals[path] = {"sha256": digest, "bytes": item["bytes"]}

    delivery = {
        path: claim for path, claim in files.items() if path in originals or _delivery_resource(path)
    }
    if (
        file_claims_sha256(originals) != lock["issuedSweepsSha256"]
        or file_claims_sha256(delivery) != lock["deliverySha256"]
    ):
        raise ValueError("Worked mesh delivery differs from its locked files")

    # Keep strict catalog verification for every native route, reader and review input.
    source = {path: claim for path, claim in files.items() if path not in delivery}
    verify_worked_files(catalog, source | originals)
