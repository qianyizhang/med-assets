"""Verify delivered ultrasound player declarations, standalone routes and files."""

import json
import re
from hashlib import sha256
from pathlib import Path

from ..artifacts import claim_identity, repo_file, source_path, unique_keys, verify_payload

PLAYER_PREFIX = "/ultrasound-player/"


def parse_player_declaration(raw: bytes, variable: str, *, source: Path | str):
    """Read JSON data from the player's single JavaScript const declaration."""
    prefix = f"const {variable} = "
    declaration = raw.decode().strip()
    if not declaration.startswith(prefix) or not declaration.endswith(";"):
        raise ValueError(f"Invalid player declaration for {variable}: {source}")
    return json.loads(declaration[len(prefix) : -1], object_pairs_hook=unique_keys)


def read_player_declaration(path: Path, variable: str):
    return parse_player_declaration(path.read_bytes(), variable, source=path)


def fingerprint(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def standalone_namespace(url: str, namespaces) -> str | None:
    if url.startswith(PLAYER_PREFIX):
        namespace, slash, _ = url.removeprefix(PLAYER_PREFIX).partition("/")
        if slash and namespace in namespaces:
            return namespace
    return None


def file_claims_sha256(files) -> str:
    pins = {path: claim_identity({**claim, "path": path}) for path, claim in files.items()}
    return fingerprint(pins)


def verify_standalone_routes(routes, *, routes_sha256: str, namespace_files_sha256):
    """Check a sealed standalone addition and return its player-relative file claims."""
    if fingerprint(routes) != routes_sha256:
        raise ValueError("Standalone additions differ from the approved route index.")
    files = {}
    by_namespace = {namespace: {} for namespace in namespace_files_sha256}
    aliases = {}
    for url, claim in routes.items():
        namespace = standalone_namespace(url, by_namespace)
        if namespace is None:
            raise ValueError(f"Standalone addition outside its approved namespace: {url}")
        name = url.removeprefix(PLAYER_PREFIX)
        path = source_path(name.removesuffix("/"))
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", path):
            raise ValueError(f"Invalid standalone addition path: {url}")
        if name.endswith("/"):
            aliases[path + "/index.html"] = claim
        else:
            files[path] = by_namespace[namespace][path] = claim
    for index, claim in aliases.items():
        if index not in files or files[index] != claim:
            url = PLAYER_PREFIX + index.removesuffix("index.html")
            raise ValueError(f"Standalone directory does not match its index: {url}")
    for namespace, pins in by_namespace.items():
        if file_claims_sha256(pins) != namespace_files_sha256[namespace]:
            raise ValueError(f"Standalone files differ from the approved {namespace} checkpoint")
    return files


def verify_player_directory(player: Path, files) -> None:
    """Require exactly the declared hydrated files in a materialized player."""
    actual = {
        path.relative_to(player).as_posix() for path in player.rglob("*") if not path.is_dir()
    }
    missing, new = sorted(files.keys() - actual), sorted(actual - files.keys())
    if missing or new:
        raise ValueError(f"Portable player files: missing {missing}; new {new}")
    for path, claim in files.items():
        verify_payload(repo_file(player, path), {**claim, "path": path})
