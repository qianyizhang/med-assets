"""Plan and apply a hash-pinned Object Library collection backup."""

from __future__ import annotations

import argparse
import fcntl
import io
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import time
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from hashlib import new as hash_new
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

import backup_stage
from r2_migration import tree_entries
from restore_collection import ENDPOINT, NoRedirect, restore

from med_assets.artifacts import (
    HEX64,
    POINTER_PREFIX,
    install_verified_bytes,
    parse_pointer,
    regular_path,
    repo_file,
    source_path,
    unique_keys,
    verify_bytes,
    verify_payload,
)
from med_assets.collection_members import COLLECTION_ID_PATTERN, member_manifest_pin
from med_assets.delivery_catalog import DELIVERY_INDEX, assets_by_path
from med_assets.governance import sync_directory, write_atomic
from med_assets.teaching_archive import checksum_members
from med_assets.ultrasound import GALLERY_MEDIA_LICENSES
from med_assets.ultrasound.review_archives import REVIEW_ROLE, ReviewArchives, review_image_owner

ROOT = Path(__file__).resolve().parents[2]
ARCHIVES = Path("transport/collection-archives.json")
IMPORTS = Path("sources/imports/SHA256SUMS")
PLAN_ROOT = Path(".artifacts/r2-backup-plans")
FOLDER = "med-assets/collections"
NAMESPACE = f"library/{FOLDER}/"
ORIGIN = ENDPOINT.removesuffix("/download")
PASSWORD = "OBJECT_LIBRARY_UPLOAD_PASSWORD"
MIB = 1024 * 1024
MAX_MIB = 32
UPLOAD_INTERVAL = 61
RATE_WINDOW = 600
MAX_UPLOAD_ATTEMPTS = 3
COLLECTION = re.compile(COLLECTION_ID_PATTERN)
PRIVATE_PART = re.compile(r"(?:^|[._-])(?:private|restricted|local[-_]?only)(?:$|[._-])", re.I)
RESTRICTED_ROOTS = (
    "experiments/dental-image26/results/",
    "experiments/ultrasound-sweep/cardiac/reference/bse/",
)
ACQUIRED_REFERENCES = Path("experiments/ultrasound-sweep/cases/acquired/references.json")
CARDIAC_REFERENCES = Path("experiments/ultrasound-sweep/cardiac/reference/sources.json")
CAROTID_REFERENCES = Path("experiments/ultrasound-sweep/carotid-survey/sources.json")
DEVELOPMENT = Path("experiments/ultrasound-sweep/development")
ORGANS_REVIEW = DEVELOPMENT / "asset-reviews/organs/findings.json"
RESEARCH = Path("experiments/ultrasound-sweep/research")
RESEARCH_REFERENCES = tuple(RESEARCH / f"{name}.json" for name in (
    "aortic-screening", "axilla", "breast", "carotid", "early-pregnancy", "gallbladder",
    "gestational", "great-vessels", "hepatopancreatic", "normal-landmarks", "pregnancy",
    "renal-splenic", "thyroid",
))
GREAT_VESSEL_SOURCES = RESEARCH / "great-vessels-sources.json"
PUBLIC_DELIVERY = Path(DELIVERY_INDEX)
DELIVERY_DOCUMENTS = (PUBLIC_DELIVERY, PUBLIC_DELIVERY.with_name("local-delivery.json"))
RIGHTS_CONTROLS = (*DELIVERY_DOCUMENTS, ACQUIRED_REFERENCES, CARDIAC_REFERENCES,
                   CAROTID_REFERENCES, *RESEARCH_REFERENCES, GREAT_VESSEL_SOURCES, ORGANS_REVIEW)
JSON_MEMBER = "members.json"
MEMBER_MANIFESTS = Path("transport/collection-members")
GAP_SUFFIX = " lists members inside its ZIP. That member list was not inspected."


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.check_output(
        ["git", "--no-lazy-fetch", *args], cwd=root, input=data,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def encoded(document: object) -> bytes:
    return (json.dumps(document, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode()


def read_json(path: Path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def exact_path(name: str) -> str:
    source_path(name)
    if PurePosixPath(name).as_posix() != name:
        raise ValueError(f"Expected a canonical repository-relative path: {name}")
    return name


def private_name(name: str) -> bool:
    parts = name.split("/")
    return (name.startswith(RESTRICTED_ROOTS)
            or any(part in {".aws", ".ssh", ".local", ".codex"} or part.startswith(".env")
                   or PRIVATE_PART.search(part) for part in parts))


def check_names(names: list[str]) -> list[str]:
    checked = [exact_path(name) for name in names]
    if not checked or len(set(checked)) != len(checked):
        raise ValueError("Select at least one distinct repository path")
    if {JSON_MEMBER, ARCHIVES.as_posix(), backup_stage.LEDGER}.intersection(checked):
        raise ValueError("The collection catalog, staging ledger and members.json are reserved for archive metadata")
    return sorted(checked)


def read_inventory(root: Path, file: Path) -> list[str]:
    path = local_path(root, file)
    if path.is_relative_to(root):
        name = path.relative_to(root).as_posix()
    else:
        name = path.as_posix()
        if sys.platform == "darwin":
            name = name.removeprefix("/private/")
    if private_name(name):
        raise ValueError("The path inventory must not be a private or credentials file")
    text = regular_path(path).read_text()
    if path.suffix.lower() == ".json" or text.lstrip().startswith(("[", "{")):
        items = json.loads(text, object_pairs_hook=unique_keys)
        if isinstance(items, dict) and items.keys() == {"paths"}:
            items = items["paths"]
        if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            raise ValueError("Expected an array of paths or an object with a paths array")
        return items
    return [line for line in text.splitlines() if line]


def local_path(root: Path, path: Path) -> Path:
    absolute = Path(os.path.abspath(root / path))
    if absolute != absolute.resolve():
        raise ValueError(f"Linked archive plan or output path: {absolute}")
    if absolute.is_relative_to(root):
        exact_path(absolute.relative_to(root).as_posix())
    return absolute


def rights_evidence(root: Path, value: str) -> dict:
    """Bind the reviewer's rights note or the exact bytes of a named evidence file."""
    if not value.strip():
        raise ValueError("Supply public rights evidence for the exact selected bytes and names")
    kind, _, text = value.partition(":")
    if kind == "note":
        if not text.strip():
            raise ValueError("Public rights note is empty")
        return {"kind": "note", "note": text}
    candidate = text if kind == "path" else value
    if kind == "path" or (
        "\n" not in candidate and len(candidate) <= 4096
        and ((root / candidate).is_file() or (root / candidate).is_symlink())
    ):
        evidence = local_path(root, Path(candidate))
        if not evidence.is_relative_to(root):
            raise ValueError("Public rights evidence file must be inside the repository")
        name = evidence.relative_to(root).as_posix()
        if private_name(name):
            raise ValueError("Public rights evidence must not point to a restricted or credentials file")
        raw = repo_file(root, name).read_bytes()
        if not raw.strip():
            raise ValueError("Public rights evidence file is empty")
        return {"kind": "file", "path": name, "sha256": digest(raw), "bytes": len(raw)}
    return {"kind": "note", "note": value}


def committed_control(root: Path, revision: str, path: Path) -> bytes:
    try:
        return git(root, "show", f"{revision}:{path.as_posix()}")
    except subprocess.CalledProcessError:
        raise ValueError(f"Missing committed archive rights control: {path}") from None


def rights_controls(root: Path, revision: str, catalog: dict) -> tuple[dict[Path, dict], dict[str, str]]:
    documents, fingerprints = {}, {}
    for path in RIGHTS_CONTROLS:
        raw = repo_file(root, path.as_posix()).read_bytes()
        if raw != committed_control(root, revision, path):
            raise ValueError(f"Archive rights control differs from HEAD: {path}")
        documents[path] = json.loads(raw, object_pairs_hook=unique_keys)
        fingerprints[path.as_posix()] = digest(raw)
    # Applied collections may be appended ahead of a commit, but existing
    # entries, including the legacy local-only media exclusions, stay pinned.
    committed_catalog = committed_control(root, revision, ARCHIVES)
    original = json.loads(committed_catalog, object_pairs_hook=unique_keys)
    for name, row in original.items():
        if encoded(catalog.get(name)) != encoded(row):
            raise ValueError(f"Committed collection catalog entry was changed or removed: {name}")
    fingerprints[ARCHIVES.as_posix()] = digest(committed_catalog)
    return documents, fingerprints


def restricted_reference(row: dict, folder: Path, paths: set[str], digests: set[str]) -> None:
    for key in ("path", "file", "archive", "poster"):
        if key in row:
            name = exact_path(row[key])
            if folder == RESEARCH:
                # assemble_tours maps the public reference basename into research/acquired.
                name = "acquired/" + PurePosixPath(name).name
            paths.add((folder / name).as_posix())
    digests.update(row[key] for key in ("sha256", "sourceSha256", "posterSha256") if key in row)


def documented_restrictions(root: Path, revision: str, catalog: dict,
                            documents: dict[Path, dict]) -> tuple[set[str], set[str]]:
    paths, digests = set(), set()
    for row in catalog.values():
        paths.update(row.get("mediaBytes", {}))
        if row.get("mediaBytes") and "checksumList" in row:
            members = checksum_members(root, row)
            digests.update(members[name]["sha256"] for name in row["mediaBytes"])
    for doc in DELIVERY_DOCUMENTS:
        data = documents[doc]
        for group in ("assets", "receipts"):
            for row in data.get(group, ()):
                if not any(row.get(flag) is True for flag in ("localOnly", "private", "restricted")):
                    continue
                paths.update(row.get("paths", ()))
                paths.update(row.get("historicalPaths", ()))
                if "path" in row:
                    paths.add(row["path"])
                if "sha256" in row:
                    digests.add(row["sha256"])
    cardiac = documents[CARDIAC_REFERENCES]
    sources = {
        ACQUIRED_REFERENCES.parent: documents[ACQUIRED_REFERENCES].values(),
        CARDIAC_REFERENCES.parent: (*cardiac["cine"].values(), cardiac["bse"]),
        CAROTID_REFERENCES.parents[1]: documents[CAROTID_REFERENCES].values(),
    }
    for folder, rows in sources.items():
        for row in rows:
            if row["license"] not in GALLERY_MEDIA_LICENSES:
                restricted_reference(row, folder, paths, digests)
    vessel_sources = documents[GREAT_VESSEL_SOURCES]["sources"]
    for owner in RESEARCH_REFERENCES:
        for key, row in documents[owner].items():
            if row["license"] in GALLERY_MEDIA_LICENSES:
                continue
            if owner.name == "gallbladder.json" and key == "gallbladder-48":
                # The legacy Gallbladder display path omits its spelling in research/acquired.
                derivative = RESEARCH / "acquired/gallbladder-short.webp"
                raw = committed_control(root, revision, derivative)
                paths.add(derivative.as_posix())
                digests.add(parse_pointer(raw)[0] if raw.startswith(POINTER_PREFIX) else digest(raw))
            restricted_reference(row, RESEARCH, paths, digests)
            if owner.name == "great-vessels.json":
                digests.add(vessel_sources[key]["mediaSha256"])
    organs = documents[ORGANS_REVIEW]
    for row in organs["records"]:
        comparison = row.get("comparison", {})
        for view in (comparison, *comparison.get("views", [])):
            source = view.get("source")
            if not isinstance(source, dict) or source.get("license") in GALLERY_MEDIA_LICENSES:
                continue
            if "sha256" in source:
                digests.add(source["sha256"])
            for field in ("baseline", "candidate", "original"):
                if field in view:
                    name = DEVELOPMENT / exact_path(view[field])
                    paths.add(name.as_posix())
                    digests.add(organs["evidenceSha256"][name.name])
    return paths, digests


def indexed_files(root: Path, names: list[str]) -> dict[str, tuple[bytes, str, bytes]]:
    indexed = {}
    selected = set(names)
    for entry in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        name = raw_name.decode()
        if name in selected:
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise ValueError(f"Unmerged archive source: {name}")
            indexed[name] = (mode, oid.decode(), stage)
    return indexed


def lfs_paths(root: Path, names: list[str]) -> set[str]:
    selected = b"".join(name.encode() + b"\0" for name in names)
    fields = git(root, "check-attr", "--cached", "-z", "--stdin", "filter", data=selected).split(b"\0")[:-1]
    return {name.decode() for name, _, filter_value in zip(
        fields[::3], fields[1::3], fields[2::3], strict=True,
    ) if filter_value == b"lfs"}


@contextmanager
def working_stream(root: Path, name: str, size: int):
    path = repo_file(root, name)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Archive source must be a regular file: {name}")
        if stream.read(len(POINTER_PREFIX)) == POINTER_PREFIX:
            raise ValueError(f"Archive source is an unhydrated LFS pointer: {name}")
        if info.st_size != size:
            raise ValueError(f"Archive source size differs from the Git revision: {name}")
        stream.seek(0)
        yield stream


def stream_member(root: Path, name: str, size: int, *, destination=None, git_blob=None) -> str:
    content = sha256()
    count = 0
    with working_stream(root, name, size) as source:
        while block := source.read(min(MIB, size - count + 1)):
            count += len(block)
            if count > size:
                raise ValueError(f"Archive source grew while reading: {name}")
            content.update(block)
            if git_blob is not None:
                git_blob.update(block)
            if destination is not None:
                destination.write(block)
    if count != size:
        raise ValueError(f"Archive source shrank while reading: {name}")
    return content.hexdigest()


def imported_paths(root: Path, revision: str) -> dict[str, str]:
    raw_ledger = repo_file(root, IMPORTS.as_posix()).read_bytes()
    if raw_ledger != committed_control(root, revision, IMPORTS):
        raise ValueError("The immutable import ledger differs from HEAD")
    return parse_import_paths(raw_ledger)


def parse_import_paths(raw: bytes) -> dict[str, str]:
    result = {}
    for line in raw.decode().splitlines():
        if not line:
            continue
        sha, name = line.split("  ", 1)
        if name in result:
            raise ValueError(f"Duplicate immutable import ledger path: {name}")
        result[name] = sha
    return result


def check_source_names(names: list[str], imported: dict[str, str], restricted: set[str], *,
                       delivery: dict | None = None) -> None:
    for name in names:
        if name in imported and (delivery is None or name not in delivery):
            raise ValueError(f"Source is protected by the immutable import ledger: {name}")
        if name in restricted or private_name(name):
            raise ValueError(f"Restricted, private or localOnly archive source: {name}")


def named_tree_entries(root: Path, revision: str, names: list[str]) -> dict:
    tree = {}
    for start in range(0, len(names), 32):
        tree.update(tree_entries(root, revision, names[start:start + 32]))
    return tree


def tree_pointer(root: Path, oid: str, size: int) -> tuple[str, int] | None:
    if size <= 1024:
        blob = git(root, "cat-file", "blob", oid)
        if blob.startswith(POINTER_PREFIX):
            return parse_pointer(blob)
    return None


def collect_members(root: Path, revision: str, names: list[str], restrictions, *,
                    delivery: dict | None = None) -> list[dict]:
    restricted, restricted_digests = restrictions
    imported = imported_paths(root, revision)
    check_source_names(names, imported, restricted, delivery=delivery)
    tree = named_tree_entries(root, revision, names)
    index = indexed_files(root, names)
    lfs = lfs_paths(root, names)
    object_format = git(root, "rev-parse", "--show-object-format").decode().strip()
    members = []
    for name in names:
        mode, oid, size = tree.get(name, (b"", "", 0))
        if mode not in (b"100644", b"100755") or index.get(name) != (mode, oid, b"0"):
            raise ValueError(f"Archive source must be a regular tracked file in HEAD and index: {name}")
        pointer, size = tree_pointer(root, oid, size) or (None, size)
        if name in imported:
            # Staging permits deletion before upload, so only direct backups get a delivery index.
            public = (delivery or {}).get(name, {})
            if (name not in lfs or pointer != imported[name] or
                    (public.get("sha256"), public.get("bytes")) != (pointer, size)):
                raise ValueError(f"Import must match the immutable import ledger, LFS and public delivery: {name}")
        if name in lfs and pointer is None:
            raise ValueError(f"Git LFS source lacks a canonical pointer: {name}")
        git_blob = hash_new(object_format, f"blob {size}\0".encode()) if pointer is None else None
        sha = stream_member(root, name, size, git_blob=git_blob)
        matches = git_blob.hexdigest() == oid if git_blob is not None else sha == pointer
        if not matches:
            raise ValueError(f"Archive source differs from the Git revision: {name}")
        if sha in restricted_digests:
            raise ValueError(f"Archive bytes match restricted or localOnly content: {name}")
        members.append({"path": name, "bytes": size, "sha256": sha, "lfs": pointer is not None})
    return members


def rights_option(evidence: dict) -> str:
    if evidence.get("kind") == "file":
        return "path:" + evidence["path"]
    if evidence.get("kind") == "note":
        return "note:" + evidence["note"]
    raise ValueError("Unsupported public rights evidence")


def validate_stage_entries(root: Path, revision: str, entries: list[dict], restrictions) -> None:
    if not entries:
        return
    restricted, restricted_digests = restrictions
    names = check_names([entry["path"] for entry in entries])
    check_source_names(names, imported_paths(root, revision), restricted)
    checked_rights = {}
    for entry in entries:
        if entry["sha256"] in restricted_digests:
            raise ValueError(f"Archive bytes match restricted or localOnly content: {entry['path']}")
        evidence = entry["rights"]
        option = rights_option(evidence)
        if evidence["kind"] == "file" and (evidence["path"] in restricted or evidence["sha256"] in restricted_digests):
            raise ValueError(f"Public rights evidence points to restricted content: {evidence['path']}")
        if option not in checked_rights:
            checked_rights[option] = rights_evidence(root, option)
        if checked_rights[option] != evidence:
            raise ValueError(f"Public rights evidence differs from the staged identity: {entry['path']}")


def verify_stage(root: Path, *, blobs: bool | None = None) -> backup_stage.StageLedger:
    ledger = backup_stage.read(root)
    if ledger.entries:
        revision = git(root, "rev-parse", "HEAD").decode().strip()
        catalog = read_json(repo_file(root, ARCHIVES.as_posix()))
        documents = {path: read_json(repo_file(root, path.as_posix())) for path in RIGHTS_CONTROLS}
        restrictions = documented_restrictions(root, revision, catalog, documents)
        validate_stage_entries(root, revision, ledger.entries, restrictions)
        if blobs is True or (blobs is None and local_path(root, backup_stage.BLOBS).exists()):
            backup_stage.verify_blobs(root, ledger.entries)
    return ledger


def add_to_stage(root: Path, names: list[str], batch: str, reason: str, rights: str) -> list[dict]:
    names = check_names(names)
    if not all(backup_stage.text_field(value) for value in (batch, reason)):
        raise ValueError("Supply a nonempty batch and reason")
    if not rights.startswith(("path:", "note:")):
        raise ValueError("Use path: or note: for public rights evidence")
    catalog_path = repo_file(root, ARCHIVES.as_posix())
    with apply_lock(catalog_path.parent):
        ledger = backup_stage.read(root)
        revision = git(root, "rev-parse", "HEAD").decode().strip()
        catalog = read_json(catalog_path)
        controls, _ = rights_controls(root, revision, catalog)
        restrictions = documented_restrictions(root, revision, catalog, controls)
        validate_stage_entries(root, revision, ledger.entries, restrictions)
        members = collect_members(root, revision, names, restrictions)
        evidence = rights_evidence(root, rights)
        delivery = assets_by_path(controls[PUBLIC_DELIVERY])
        existing = {entry["path"]: entry for entry in ledger.entries}
        additions = []
        for member in members:
            name = member["path"]
            if not member["lfs"]:
                raise ValueError(f"Backup staging requires a tracked Git LFS payload: {name}")
            route = delivery.get(name, {})
            entry = {key: member[key] for key in ("path", "sha256", "bytes")}
            entry.update(sourceCommit=revision, batch=batch, reason=reason, rights=evidence,
                         inDeliveryIndex=all(route.get(key) == entry[key] for key in ("sha256", "bytes")))
            if name in existing and existing[name] != entry:
                raise ValueError(f"Conflicting backup-stage entry: {name}")
            additions.append(entry)
        validate_stage_entries(root, revision, additions, restrictions)
        for entry in additions:
            backup_stage.install_blob(root, entry)
        if git(root, "rev-parse", "HEAD").decode().strip() != revision:
            raise ValueError("Git HEAD changed while staging recovery bytes")
        if backup_stage.read(root).raw != ledger.raw:
            raise ValueError("Backup-stage ledger changed while staging recovery bytes")
        combined = existing | {entry["path"]: entry for entry in additions}
        if combined != existing:
            backup_stage.write(root, [combined[name] for name in sorted(combined)])
        return additions


def require_committed_stage(root: Path, revision: str, ledger: backup_stage.StageLedger) -> None:
    name = backup_stage.LEDGER
    if ledger.raw != git(root, "show", f"{revision}:{name}") or ledger.raw != git(root, "show", f":{name}"):
        raise ValueError("The plan requires the complete committed backup-stage ledger in HEAD, index and checkout")


def collect_staged_members(root: Path, revision: str, ledger: backup_stage.StageLedger, restrictions) -> list[dict]:
    entries = ledger.entries
    names = check_names([entry["path"] for entry in entries])
    validate_stage_entries(root, revision, entries, restrictions)
    if indexed_files(root, names) or named_tree_entries(root, revision, names):
        raise ValueError("Commit staged-source removals before planning the flush")
    for name in names:
        if repo_file(root, name, exists=False).exists():
            raise ValueError(f"Staged source still exists at its original path: {name}")
    by_commit = {}
    for entry in entries:
        by_commit.setdefault(entry["sourceCommit"], []).append(entry)
    for commit, group in by_commit.items():
        if len(commit) != len(revision) or subprocess.run(
            ["git", "--no-lazy-fetch", "merge-base", "--is-ancestor", commit, revision],
            cwd=root, capture_output=True,
        ).returncode:
            raise ValueError(f"Backup-stage source commit is not an ancestor of HEAD: {commit}")
        controls = {path: json.loads(committed_control(root, commit, path), object_pairs_hook=unique_keys)
                    for path in RIGHTS_CONTROLS}
        catalog = json.loads(committed_control(root, commit, ARCHIVES), object_pairs_hook=unique_keys)
        restricted, restricted_digests = documented_restrictions(root, commit, catalog, controls)
        imported = parse_import_paths(committed_control(root, commit, IMPORTS))
        check_source_names([entry["path"] for entry in group], imported, restricted)
        tree = named_tree_entries(root, commit, [entry["path"] for entry in group])
        for entry in group:
            name = entry["path"]
            if entry["sha256"] in restricted_digests:
                raise ValueError(f"Archive bytes matched restricted or localOnly content at the source commit: {name}")
            mode, oid, size = tree.get(name, (b"", "", 0))
            if (mode not in (b"100644", b"100755")
                    or tree_pointer(root, oid, size) != (entry["sha256"], entry["bytes"])):
                raise ValueError(f"Staged identity differs from the historical Git LFS pointer: {name}")
    require_committed_stage(root, revision, ledger)
    backup_stage.verify_blobs(root, entries)
    return [{**entry, "lfs": True} for entry in entries]


def retained_report(root: Path, names: list[str]):
    from assetkit.retention import explain

    readers, gaps = explain(root, names)
    return {name: [list(row) for row in readers[name]] for name in names}, gaps


def member_record(member: dict, rights: dict) -> dict:
    return {"bytes": member["bytes"], "sha256": member["sha256"], "role": "payload",
            "attribution": member.get("rights", rights)}


def collection_groups(root, revision, members, rights, limit):
    """Archive bound review images in independently mountable, single-role chunks."""
    bindings = {}
    general, reviews = [], []
    for member in members:
        name = member["path"]
        owner = review_image_owner(name)
        if owner is not None and owner not in bindings:
            path = owner / "reviews.json"
            if git(root, "ls-tree", "--name-only", revision, "--", path.as_posix()):
                raw = committed_control(root, revision, path)
                if raw != repo_file(root, path.as_posix()).read_bytes():
                    raise ValueError(f"Review bindings differ from HEAD: {path}")
                bindings[owner] = json.loads(raw, object_pairs_hook=unique_keys).get("evidenceSha256", {})
            else:
                bindings[owner] = {}
        pin = bindings[owner].get(Path(name).relative_to(owner).as_posix()) if owner else None
        if pin is not None and pin != member["sha256"]:
            raise ValueError(f"Review witness differs from its bound identity: {name}")
        (reviews if pin is not None else general).append(member)
    return [(group, compression, role)
            for partition, role in ((general, None), (reviews, REVIEW_ROLE))
            for group, compression in zip_groups(partition, rights, limit)]


def zip_groups(members: list[dict], rights: dict, limit: int) -> list[tuple[list[dict], int]]:
    # Stored entries have 30 + 46 fixed header bytes, plus the filename twice.
    # The ZIP end record costs 22 bytes, and an empty members.json is three bytes.
    overhead = 22 + 76 + 2 * len(JSON_MEMBER) + len(b"{}\n")
    groups = []
    current = []
    size = overhead
    for member in members:
        name = member["path"]
        # Strip the braces and newline for this entry's contribution to members.json.
        manifest_bytes = len(encoded({name: member_record(member, rights)})) - 3
        cost = 76 + 2 * len(name.encode()) + member["bytes"] + manifest_bytes
        if size + cost + bool(current) > limit or len(current) == 65_534:
            if current:
                groups.append((current, ZIP_STORED))
            current = []
            size = overhead
        if overhead + cost > limit:
            groups.append(([member], ZIP_DEFLATED))
            continue
        size += cost + bool(current)
        current.append(member)
    if current:
        groups.append((current, ZIP_STORED))
    return groups


def zip_entry(name: str) -> ZipInfo:
    entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = (stat.S_IFREG | 0o644) << 16
    return entry


class BoundedZip(io.BytesIO):
    def __init__(self, limit: int):
        super().__init__()
        self.limit = limit

    def write(self, data):
        if self.tell() + len(data) > self.limit:
            raise ValueError("Archive exceeds the planned ZIP byte bound")
        return super().write(data)


def zip_bytes(root: Path, group: list[dict], rights: dict, compression: int, limit: int, *, staged: bool) -> bytes:
    data = BoundedZip(limit)
    with ZipFile(data, "w", allowZip64=False) as archive:
        for row in group:
            entry = zip_entry(row["path"])
            entry.compress_type = compression
            entry.file_size = row["bytes"]
            source = backup_stage.blob_name(row) if staged else row["path"]
            with archive.open(entry, "w") as output:
                observed = stream_member(root, source, row["bytes"], destination=output)
            if observed != row["sha256"]:
                raise ValueError(f"Archive source changed while packing: {row['path']}")
        archive.writestr(zip_entry(JSON_MEMBER),
                         encoded({row["path"]: member_record(row, rights) for row in group}))
    return data.getvalue()


def summary(members: list[dict], chunks: list[dict]) -> dict:
    lfs = [row for row in members if row["lfs"]]
    lfs_bytes = sum(row["bytes"] for row in lfs)
    total = sum(row["bytes"] for row in members)
    return {"files": len(members), "lfsFiles": len(lfs), "lfsBytes": lfs_bytes,
            "plainGitFiles": len(members) - len(lfs), "plainGitBytes": total - lfs_bytes,
            "payloadBytes": total, "chunks": len(chunks),
            "zipBytes": sum(row["bytes"] for row in chunks)}


def plan_body(root: Path, collection: str, names: list[str], rights: dict, max_mib: int,
              catalog: dict, *, stage: Path | None = None, previous: dict | None = None,
              ledger: backup_stage.StageLedger | None = None) -> dict:
    if not isinstance(collection, str) or not COLLECTION.fullmatch(collection):
        raise ValueError("Collection ID must use lowercase letters, digits and internal hyphens")
    if type(max_mib) is not int or not 1 <= max_mib <= MAX_MIB:
        raise ValueError("Maximum ZIP size must be between 1 and 32 MiB")
    revision = git(root, "rev-parse", "HEAD").decode().strip()
    controls, control_pins = rights_controls(root, revision, catalog)
    restrictions = documented_restrictions(root, revision, catalog, controls)
    if ledger is None:
        names = check_names(names)
        members = collect_members(root, revision, names, restrictions,
                                  delivery=assets_by_path(controls[PUBLIC_DELIVERY]))
        source = {}
    else:
        members = collect_staged_members(root, revision, ledger, restrictions)
        names = [member["path"] for member in members]
        source = {"sourceMode": "backup-stage", "backupStageSha256": ledger.sha256}
    readers, gaps = retained_report(root, names)
    groups = collection_groups(root, revision, members, rights, max_mib * MIB)
    mounted = ReviewArchives.read(root).members if any(role for _, _, role in groups) else {}
    chunks = []
    proposals = {}
    for i, (group, compression, role) in enumerate(groups, 1):
        archive = collection if len(groups) == 1 else f"{collection}-{i:02d}"
        filename = f"{archive}.zip"
        raw = zip_bytes(root, group, rights, compression, max_mib * MIB, staged=ledger is not None)
        sha = digest(raw)
        row = {"file": filename, "bytes": len(raw), "sha256": sha, "payloads": len(group),
               "payloadBytes": sum(member["bytes"] for member in group),
               "key": f"{NAMESPACE}{sha}--{filename}"}
        if role:
            for member in group:
                owner = mounted.get(root / member["path"])
                if owner and owner[0] != archive:
                    raise ValueError(f"Review witness is already mounted by {owner[0]}: {member['path']}")
            row["role"] = role
        if archive in catalog:
            existing = catalog[archive]
            identity = {key: value for key, value in existing.items()
                        if key != "membersManifest"}
            if identity != row:
                raise ValueError(f"Collection catalog already pins different bytes: {archive}")
            pin = member_manifest_pin(existing)
            if ledger is not None and pin is None:
                raise ValueError(f"Staged flush cannot reuse a catalog entry without a pinned member manifest: {archive}")
            if pin is not None:
                with ZipFile(io.BytesIO(raw)) as packed:
                    verify_bytes(packed.read(JSON_MEMBER), pin)
                verify_payload(repo_file(root, pin["path"]), pin)
        if stage is not None:
            (stage / filename).write_bytes(raw)
        chunks.append({"id": archive, **row, "members": [member["path"] for member in group],
                       "compression": "deflate" if compression == ZIP_DEFLATED else "stored"})
        proposals[archive] = row
    if previous is not None:
        # Resume the same plan after its own catalog entries add recovery readers or gaps.
        previous_gaps = previous["retainedReport"]["coverageGaps"]
        own_gaps = {archive + GAP_SUFFIX for archive in proposals if archive in catalog}
        gaps = [gap for gap in gaps if gap not in own_gaps or gap in previous_gaps]
        previous_readers = previous["retainedReport"]["readers"]
        own_readers = {
            (f"Declared recovery member · {archive}", pin["path"])
            for archive in proposals if (pin := member_manifest_pin(catalog.get(archive, {})))
        }
        readers = {
            name: [match for match in matches
                   if tuple(match) not in own_readers or list(match) in previous_readers[name]]
            for name, matches in readers.items()
        }
    for row in members:
        row["retainedReaders"] = readers[row["path"]]
    return {"schemaVersion": 1, "baseCommit": revision, "collection": collection, **source,
            "maxZipMiB": max_mib, "rightsEvidence": rights, "rightsControlsSha256": control_pins,
            "members": members,
            "retainedReport": {"readers": readers, "coverageGaps": gaps},
            "chunks": chunks, "proposedCatalogEntries": proposals, "totals": summary(members, chunks)}


def markdown_text(value: object) -> str:
    return str(value).replace("<", "&lt;").replace("|", "\\|").replace("\n", "<br>")


def plan_markdown(plan: dict, path: Path) -> str:
    totals = plan["totals"]
    rows = [
        f"# Collection backup plan · {plan['collection']}", "",
        f"Base commit `{plan['baseCommit']}`", "",
        f"Plan SHA-256 `{plan['planSha256']}`", "",
        f"{totals['files']} files across {totals['chunks']} chunks. "
        f"{totals['lfsFiles']} LFS files ({totals['lfsBytes']:,} bytes) and "
        f"{totals['plainGitFiles']} plain-Git files ({totals['plainGitBytes']:,} bytes).", "",
        f"Public rights evidence · {markdown_text(plan['rightsEvidence'])}", "",
        "Imported sources require matching original, LFS and public Gallery identities. "
        "Restricted and local-only content, linked paths and unhydrated pointers were excluded.", "",
        "| Chunk | Role | ZIP bytes | Payload files | ZIP SHA-256 |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    rows.extend(f"| `{row['file']}` | {row.get('role', 'general')} | {row['bytes']:,} | {row['payloads']} | `{row['sha256']}` |"
                for row in plan["chunks"])
    rows += ["", "## Selected paths", ""]
    if plan.get("sourceMode") == "backup-stage":
        rows += [f"Backup-stage ledger SHA-256 `{plan['backupStageSha256']}`", "",
                 "| Original path | Source commit | Batch | Reason | Public rights |",
                 "| --- | --- | --- | --- | --- |"]
        rows.extend("| " + " | ".join(markdown_text(member[key]) for key in
                    ("path", "sourceCommit", "batch", "reason", "rights")) + " |"
                    for member in plan["members"])
    else:
        groups = {}
        for row in plan["members"]:
            folder = str(PurePosixPath(row["path"]).parent)
            groups[folder] = groups.get(folder, 0) + 1
        rows.extend(f"- {markdown_text(folder)} · {count}" for folder, count in sorted(groups.items()))
    rows += ["", "## Retained readers", ""]
    readers = plan["retainedReport"]["readers"]
    active = [(name, reason, owner) for name, matches in readers.items() for reason, owner in matches]
    if active:
        rows += ["Review these bindings before any future tracked-path retirement.", "",
                 "| Selected path | Reader | Owner |", "| --- | --- | --- |"]
        rows.extend("| " + " | ".join(map(markdown_text, row)) + " |" for row in active)
    else:
        rows.append("The retained-path scan reported no active readers.")
    for gap in plan["retainedReport"]["coverageGaps"]:
        rows.append(f"- Coverage gap · {markdown_text(gap)}")
    rows += ["", "External consumers and dynamic paths need their own review.", "",
             "## Apply after plan approval", "", "```sh",
             "uv run python transport/tools/archive_collection.py apply --plan "
             + shlex.quote(str(path)) + " --plan-sha256 " + plan["planSha256"],
             "```", ""]
    return "\n".join(rows)


def protect_outputs(root: Path, paths: list[Path]) -> None:
    for path in paths:
        if path.is_relative_to(root):
            name = exact_path(path.relative_to(root).as_posix())
            if path == root / ARCHIVES:
                raise ValueError("The collection catalog is reserved for verified apply")
            if git(root, "--literal-pathspecs", "ls-files", "-z", "--", name):
                raise ValueError(f"Archive report would overwrite a tracked path: {name}")
        regular_path(path, exists=False)


def make_plan(root: Path, collection: str, names: list[str], rights: str | None, max_mib: int,
              output: Path, *, ledger: backup_stage.StageLedger | None = None) -> dict:
    output = local_path(root, output)
    target, report = (output / name for name in ("plan.json", "plan.md"))
    protect_outputs(root, [target, report])
    catalog = read_json(repo_file(root, ARCHIVES.as_posix()))
    evidence = {"kind": "per-member"} if ledger is not None else rights_evidence(root, rights or "")
    body = plan_body(root, collection, names, evidence, max_mib, catalog, ledger=ledger)
    plan = {**body, "planSha256": digest(encoded(body))}
    output.mkdir(parents=True, exist_ok=True)
    write_atomic(target, json.dumps(plan, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    write_atomic(report, plan_markdown(plan, target))
    return plan


@contextmanager
def apply_lock(folder: Path):
    descriptor = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another collection apply is using the catalog") from None
        yield
    finally:
        os.close(descriptor)


def upload_password(root: Path) -> str:
    secret = os.environ.get(PASSWORD)
    env_file = root / ".env.local"
    if not secret and (env_file.exists() or env_file.is_symlink()):
        try:
            lines = repo_file(root, ".env.local").read_text().splitlines()
        except UnicodeError:
            raise ValueError("The .env.local file is not valid UTF-8") from None
        for line in lines:
            key, _, value = line.strip().removeprefix("export ").partition("=")
            if key.strip() == PASSWORD:
                try:
                    parts = shlex.split(value, comments=True)
                except ValueError:
                    raise ValueError(f"Invalid {PASSWORD} setting in .env.local") from None
                if len(parts) != 1:
                    raise ValueError(f"Invalid {PASSWORD} setting in .env.local")
                secret = parts[0]
                break
    if not secret or secret.strip() != secret or any(ord(char) < 32 or ord(char) > 126 for char in secret):
        raise ValueError(f"Set {PASSWORD} in .env.local or the process environment")
    return secret


def retry_delay(error: HTTPError, fallback: int) -> float:
    value = error.headers.get("Retry-After", "")
    if value.isascii() and value.isdecimal() and len(value) <= 12:
        return float(value)
    try:
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (ValueError, OverflowError, OSError):
        return float(fallback)


class ObjectLibrary:
    """The readback always uses anonymous GET and never follows redirects."""

    def __init__(self, root: Path):
        self.root = root
        self.opener = build_opener(NoRedirect())
        self.rate_file = local_path(root, PLAN_ROOT / ".upload-rate.json")

    def request(self, url: str, *, limit: int, data: bytes | None = None, headers=None) -> bytes:
        request = Request(url, data=data, headers={
            "User-Agent": "ObjectLibraryCLI/1.1", "Accept-Encoding": "identity", **(headers or {}),
        })
        try:
            with self.opener.open(request, timeout=180) as response:
                expected = {200} if data is None else {200, 201}
                if response.status not in expected:
                    raise ValueError(f"Unexpected Object Library HTTP {response.status}")
                if response.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("Unexpected Object Library transport encoding")
                raw = response.read(limit + 1)
        except HTTPError:
            raise
        except URLError:
            raise ValueError("Object Library request failed before a verified response") from None
        if len(raw) > limit:
            raise ValueError("Object Library response exceeds the expected byte bound")
        return raw

    def download(self, row: dict, *, absent_ok: bool = False) -> bytes | None:
        try:
            raw = self.request(ENDPOINT + "?" + urlencode({"key": row["key"]}), limit=row["bytes"])
        except HTTPError as error:
            if absent_ok and error.code == 404:
                return None
            wait = f"; retry after {int(retry_delay(error, RATE_WINDOW))} seconds" if (
                error.code in (429, 503) and "Retry-After" in error.headers) else ""
            raise ValueError(f"Anonymous Object Library readback failed (HTTP {error.code}){wait}") from None
        return verify_bytes(raw, {**row, "path": row["file"]})

    def limit_uploads(self, path: Path, delay: float) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, json.dumps({"notBefore": time.time() + delay}) + "\n")

    def wait_to_upload(self) -> None:
        journal = regular_path(self.rate_file, exists=False)
        if journal.exists():
            deadline = read_json(journal)["notBefore"]
            if type(deadline) not in (int, float) or not 0 <= deadline < 10**13:
                raise ValueError("Invalid Object Library upload rate journal")
            if (remaining := deadline - time.time()) > 0:
                time.sleep(remaining)
        # Record before issuing the request so interruption and failed attempts count.
        self.limit_uploads(journal, UPLOAD_INTERVAL)

    def upload(self, row: dict, data: bytes, secret: str) -> None:
        url = ORIGIN + "/api/upload?" + urlencode({"folder": FOLDER, "name": row["file"]})
        for attempt in range(MAX_UPLOAD_ATTEMPTS):
            self.wait_to_upload()
            try:
                receipt = json.loads(self.request(url, limit=64 * 1024, data=data, headers={
                    "Content-Type": "application/octet-stream", "Content-Length": str(len(data)),
                    "x-upload-password": secret, "x-content-sha256": row["sha256"],
                }), object_pairs_hook=unique_keys)
            except HTTPError as error:
                code = error.code
                if code == 403:
                    if error.headers.get_content_type() == "application/json":
                        raise ValueError("Object Library API denied the upload (HTTP 403); check upload authorization") from None
                    raise ValueError("Object Library edge/client block (HTTP 403; non-JSON response)") from None
                if code == 429:
                    wait = max(RATE_WINDOW, retry_delay(error, RATE_WINDOW))
                    self.limit_uploads(self.rate_file, wait)
                    raise ValueError(f"Object Library rate limit (HTTP 429); retry after {int(wait)} seconds") from None
                if code != 503:
                    raise ValueError(f"Object Library upload refused (HTTP {code})") from None
                wait = max(UPLOAD_INTERVAL, retry_delay(error, UPLOAD_INTERVAL))
                self.limit_uploads(self.rate_file, wait)
                if attempt == MAX_UPLOAD_ATTEMPTS - 1:
                    raise ValueError(f"Object Library upload refused (HTTP 503); retry after {int(wait)} seconds") from None
                if self.download(row, absent_ok=True) is not None:
                    return
                continue
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Object Library upload returned an invalid receipt") from None
            if not isinstance(receipt, dict) or receipt.get("key") != row["key"]:
                raise ValueError("Object Library upload returned a key outside the approved content identity")
            return


def load_approved_plan(root: Path, path: Path, expected: str) -> tuple[dict, dict]:
    if not HEX64.fullmatch(expected):
        raise ValueError("--plan-sha256 must be the exact lowercase SHA-256 from the reviewed plan")
    plan = read_json(regular_path(local_path(root, path)))
    if not isinstance(plan, dict):
        raise ValueError("Expected a collection plan object")
    body = {key: value for key, value in plan.items() if key != "planSha256"}
    if plan.get("planSha256") != expected or digest(encoded(body)) != expected:
        raise ValueError("Collection plan does not match its approved SHA-256")
    if type(body.get("schemaVersion")) is not int or body["schemaVersion"] != 1:
        raise ValueError("Unsupported collection plan schema")
    if body["baseCommit"] != git(root, "rev-parse", "HEAD").decode().strip():
        raise ValueError("Git HEAD differs from the approved collection plan")
    if body.get("sourceMode") not in (None, "backup-stage"):
        raise ValueError("Unsupported collection source mode")
    return plan, body


def check_approved_stage(root: Path, body: dict) -> backup_stage.StageLedger:
    ledger = backup_stage.read(root)
    if ledger.sha256 != body["backupStageSha256"]:
        raise ValueError("Backup-stage ledger differs from the approved collection plan")
    return ledger


def receipt_markdown(receipt: dict) -> str:
    totals = receipt["totals"]
    rows = [f"# Collection backup applied · {receipt['collection']}", "",
            f"Reviewed plan SHA-256 `{receipt['planSha256']}`", "",
            f"Fresh restore verified {totals['files']} files from {totals['chunks']} anonymous Object Library reads.", "",
            "| Collection entry | Transfer | Restored files |",
            "| --- | --- | ---: |"]
    rows.extend(f"| `{row['id']}` | {row['transfer']} | {row['restoredFiles']} |" for row in receipt["chunks"])
    return "\n".join([*rows, ""])


def restore_readbacks(root: Path, body: dict, stage: Path, zipped: Path,
                      library: ObjectLibrary) -> tuple[list[dict], dict[str, bytes]]:
    results = []
    manifests = {}
    restored = stage / "restored"
    for row in body["chunks"]:
        raw = library.download(row, absent_ok=True)
        transfer = "existing verified object"
        if raw is None:
            source = repo_file(zipped, row["file"])
            payload = verify_bytes(source.read_bytes(), {**row, "path": row["file"]})
            library.upload(row, payload, upload_password(root))
            raw = library.download(row)
            transfer = "uploaded"
        if raw is None:
            raise ValueError(f"Object Library did not supply readback for {row['file']}")
        readback = stage / "readback.zip"
        readback.write_bytes(raw)
        count = restore(row, restored, readback, repo=root)
        if count != row["payloads"]:
            raise ValueError(f"Fresh restore did not install the exact members of {row['id']}")
        with ZipFile(io.BytesIO(raw)) as packed:
            manifests[row["id"]] = packed.read(JSON_MEMBER)
        results.append({"id": row["id"], "key": row["key"], "sha256": row["sha256"], "bytes": row["bytes"],
                        "transfer": transfer, "restoredFiles": count})
    observed_names = {path.relative_to(restored).as_posix() for path in restored.rglob("*") if path.is_file()}
    if observed_names != {member["path"] for member in body["members"]}:
        raise ValueError("Fresh restore differs from the approved original member names")
    return results, manifests


def apply_plan(root: Path, path: Path, expected: str) -> dict:
    path = local_path(root, path)
    plan, body = load_approved_plan(root, path, expected)
    output = path.parent
    receipt_json, receipt_md = (output / name for name in ("apply-receipt.json", "apply-receipt.md"))
    protect_outputs(root, [receipt_json, receipt_md])
    catalog_file = repo_file(root, ARCHIVES.as_posix())
    with apply_lock(catalog_file.parent), TemporaryDirectory(prefix=".collection-apply-", dir=output) as scratch:
        stage = Path(scratch)
        catalog_bytes = catalog_file.read_bytes()
        catalog = json.loads(catalog_bytes, object_pairs_hook=unique_keys)
        ledger = None
        evidence = body["rightsEvidence"]
        if body.get("sourceMode") == "backup-stage":
            ledger = check_approved_stage(root, body)
            evidence = {"kind": "per-member"}
        elif rights_evidence(root, rights_option(evidence)) != evidence:
            raise ValueError("Public rights evidence differs from the approved collection plan")
        reviewed = plan_body(root, body["collection"], [item["path"] for item in body["members"]],
                             evidence, body["maxZipMiB"], catalog,
                             stage=stage, previous=body, ledger=ledger)
        if encoded(reviewed) != encoded(body):
            raise ValueError("Sources, chunk identities or retained readers differ from the approved plan")
        if reviewed["baseCommit"] != git(root, "rev-parse", "HEAD").decode().strip():
            raise ValueError("Git HEAD changed while assembling the approved ZIPs")
        if catalog_file.read_bytes() != catalog_bytes:
            raise ValueError("Collection archive catalog changed while preparing the apply")
        zip_dir = local_path(root, output / "zips")
        zips = [zip_dir / row["file"] for row in reviewed["chunks"]]
        protect_outputs(root, zips)
        zip_dir.mkdir(exist_ok=True)
        for target, row in zip(zips, reviewed["chunks"], strict=True):
            claim = {**row, "path": target.name}
            if target.exists():
                verify_payload(target, claim)
            else:
                # Stage and destination are on the same volume. Linking is exclusive.
                os.link(stage / target.name, target)
        if ledger is not None:
            check_approved_stage(root, body)
        results, manifests = restore_readbacks(root, reviewed, stage, zip_dir, ObjectLibrary(root))
        if catalog_file.read_bytes() != catalog_bytes:
            raise ValueError("Collection archive catalog changed during readback")
        if reviewed["baseCommit"] != git(root, "rev-parse", "HEAD").decode().strip():
            raise ValueError("Git HEAD changed during Object Library verification")
        if ledger is not None:
            check_approved_stage(root, body)
        update = dict(catalog)
        for row in reviewed["chunks"]:
            collection = row["id"]
            entry = catalog.get(collection, reviewed["proposedCatalogEntries"][collection])
            if member_manifest_pin(entry) is None and collection not in catalog:
                raw = manifests[collection]
                relative = (MEMBER_MANIFESTS / f"{collection}.json").as_posix()
                target = repo_file(root, relative, exists=False)
                target.parent.mkdir(parents=True, exist_ok=True)
                pin = {"path": relative, "sha256": digest(raw), "bytes": len(raw)}
                install_verified_bytes(raw, target, pin)
                with target.open("rb") as stream:
                    os.fsync(stream.fileno())
                sync_directory(target.parent)
                entry = {**entry, "membersManifest": pin}
            update[collection] = entry
        if update != catalog:
            write_atomic(catalog_file, json.dumps(update, indent=2, ensure_ascii=False) + "\n")
        receipt = {"schemaVersion": 1, "collection": plan["collection"], "baseCommit": plan["baseCommit"],
                   "planSha256": plan["planSha256"], "totals": plan["totals"], "chunks": results}
        write_atomic(receipt_json, json.dumps(receipt, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        write_atomic(receipt_md, receipt_markdown(receipt))
        if ledger is not None:
            require_committed_stage(root, body["baseCommit"], check_approved_stage(root, body))
            backup_stage.write(root, [])
    return receipt


def main(argv=None, *, root: Path = ROOT) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Create a read-only dry-run report")
    plan.add_argument("--collection", required=True)
    plan.add_argument("--path", action="append", default=[], help="Exact source path, repeat as needed")
    plan.add_argument("--paths-file", type=Path, help="JSON inventory or one literal path per line")
    plan.add_argument("paths", nargs="*", help="Exact repository-relative source paths")
    plan.add_argument("--rights-evidence", required=True, help="Public rights evidence file or review note")
    plan.add_argument("--max-zip-mib", type=int, default=MAX_MIB)
    plan.add_argument("--out-dir", type=Path)
    plan.add_argument("--dry-run", action="store_true", help="Planning always runs as a dry run")
    apply = commands.add_parser("apply", help="Use the approved exact plan to upload and verify a collection")
    apply.add_argument("--plan", type=Path, required=True)
    apply.add_argument("--plan-sha256", required=True)
    args = parser.parse_args(argv)
    root = root.resolve()
    try:
        if args.command == "plan":
            if not COLLECTION.fullmatch(args.collection):
                raise ValueError("Collection ID must use lowercase letters, digits and internal hyphens")
            names = args.path + args.paths
            if args.paths_file is not None:
                names += read_inventory(root, args.paths_file)
            output = args.out_dir if args.out_dir is not None else PLAN_ROOT / args.collection
            result = make_plan(root, args.collection, names, args.rights_evidence, args.max_zip_mib, output)
            print(f"Dry-run plan {result['planSha256']} at {root / output}")
        else:
            result = apply_plan(root, args.plan, args.plan_sha256)
            print(f"{result['collection']}: verified and restored {result['totals']['files']} files")
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Collection archive refused: {error}\n")


if __name__ == "__main__":
    main()
