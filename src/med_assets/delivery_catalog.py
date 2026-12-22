"""Path bindings for immutable Anatomy Gallery delivery routes."""

import re

from .artifacts import claim_identity, source_path

ADMISSION = "sites/anatomy-gallery/library-admission.json"
DELIVERY_INDEX = "sites/anatomy-gallery/app/src/content/assets/delivery-index.json"
DELIVERY_CACHE = "sites/anatomy-gallery/.local/recovery/delivery"
GALLERY_ROUTE = re.compile(r"/assets/([0-9a-f]{64})/([A-Za-z0-9_.-]+)")


def gallery_filename(route: str, digest: str) -> str:
    match = GALLERY_ROUTE.fullmatch(route)
    if match is None or match[2] in {".", ".."} or match[1] != digest:
        raise ValueError(f"Malformed immutable Gallery recovery route: {route}")
    return match[2]


def verify_gallery_route(catalog: dict, route: str, path: str, identity: tuple[str, int]) -> None:
    """A package can move while its issued public URL stays fixed."""
    digest, _ = identity
    filename = gallery_filename(route, digest)
    matches = [row for row in catalog["assets"] if row["sha256"] == digest and row["name"] == filename]
    if len(matches) != 1:
        raise ValueError(f"Unknown or ambiguous public Gallery recovery route: {route}")
    (entry,) = matches
    if (
        not isinstance(entry.get("paths", []), list)
        or not isinstance(entry.get("historicalPaths", []), list)
        or claim_identity(entry | {"path": path}) != identity
        or any(entry.get(flag) is True for flag in ("localOnly", "private", "restricted"))
    ):
        raise ValueError(f"Gallery recovery differs from the published identity of {path}")


def current_paths(asset: dict) -> list[str]:
    paths = asset.get("paths", [asset["path"]] if asset.get("path") else [])
    if not isinstance(paths, list):
        raise ValueError("Current delivery paths must be a list")
    return paths


def assets_by_path(catalog: dict) -> dict[str, dict]:
    result = {}
    for asset in catalog["assets"]:
        for path in current_paths(asset):
            source_path(path)
            if path in result:
                raise ValueError(f"Ambiguous current delivery path: {path}")
            result[path] = asset
    return result
