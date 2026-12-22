"""Exact admission and reverse dependencies for the candidate Gallery Library."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal, TypedDict

from pydantic import Field, model_validator

from med_assets.artifacts import claim_identity, repo_file, source_path, unique_keys
from med_assets.delivery_catalog import ADMISSION as ADMISSION
from med_assets.delivery_catalog import DELIVERY_INDEX
from med_assets.gallery_recovery import archived_model
from med_assets.governance import encode_ledger
from med_assets.teaching import CurrentTeaching

from .blobs import verify
from .errors import AssetKitError
from .models import AssetModel
from .package_records import PackagePaths, record_assets
from .recovery import GalleryRecovery, observe_export_recovery
from .registry import AssetRegistry, BytePin, Export, ExportRef

CANDIDATE_READER = "sites/anatomy-gallery/app/src/content/gallery/library-compiler.js"
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class LibraryReader(AssetModel):
    family: str = Field(min_length=1)
    route: str = Field(pattern=r"^library/[^/]+(?:/[^/]+)?$")
    role: Literal["family-media", "listed-revision", "recommended-revision"]

    @model_validator(mode="after")
    def _exact_route(self) -> LibraryReader:
        source_path(self.route)
        return self


class Disposition(AssetModel):
    kind: Literal["replay-only", "historical", "frozen", "unavailable", "delivery-only"]
    evidence: str
    reason: str = Field(min_length=1)
    collection: str | None = Field(default=None, min_length=1)


class LibraryFile(AssetModel):
    sha256: Digest
    bytes: Annotated[int, Field(strict=True, gt=0)]


class Admission(LibraryFile):
    readers: tuple[LibraryReader, ...] = Field(min_length=1)
    ref: ExportRef | None = None
    entry_id: str | None = Field(default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    disposition: Disposition | None = None
    unavailable: str | None = None

    @model_validator(mode="after")
    def _one_owner(self) -> Admission:
        if (self.ref is None) == (self.disposition is None):
            raise ValueError("Expected exactly one native ref or retained disposition")
        if (self.entry_id is not None) != (self.disposition is not None):
            raise ValueError("Expected a Gallery entry ID on every retained disposition")
        if bool(self.unavailable) != bool(
            self.disposition and self.disposition.kind == "unavailable"
        ):
            raise ValueError("Unavailable status must match the disposition")
        if len(set(self.readers)) != len(self.readers):
            raise ValueError("Duplicate Gallery reader")
        return self


class LibraryAdmission(AssetModel):
    schema_version: Literal[2]
    paths: dict[str, Admission] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_entries(self) -> LibraryAdmission:
        identities = [row.ref.key if row.ref else row.entry_id for row in self.paths.values()]
        if len(set(identities)) != len(identities):
            raise ValueError("Duplicate Gallery admission identity")
        return self


class CompiledReader(LibraryFile):
    path: str
    reader: LibraryReader
    unavailable: str | None = None


class CompiledSelection(LibraryFile):
    path: str
    task_id: str
    family_id: str
    collection: str


class SelectionBinding(CompiledSelection):
    ref: ExportRef
    assessment_sha256: Digest


class CompiledLibrary(AssetModel):
    files: tuple[CompiledReader, ...]
    selections: tuple[CompiledSelection, ...]


def _document(repo: Path, path: str) -> Any:
    return json.loads(repo_file(repo, path).read_bytes(), object_pairs_hook=unique_keys)


def _native_exports(registry: AssetRegistry) -> dict[str, list[tuple[ExportRef, Export]]]:
    exports: dict[str, list[tuple[ExportRef, Export]]] = defaultdict(list)
    for asset, revision, export in registry.iter_exports():
        record = asset.source_manifest
        if record and PurePosixPath(record).name == "asset.record.json":
            ref = ExportRef(asset=asset.id, revision=revision.id, export=export.id)
            exports[export.path].append((ref, export))
    return exports


def _available_native_export(registry: AssetRegistry, path: str, export: Export) -> bool:
    if export.storage_status in {"verified", "pointer-match"}:
        return True
    if (
        export.storage_status == "missing"
        and isinstance(export.recovery, GalleryRecovery)
        and export.sha256
        and export.bytes
    ):
        observed = observe_export_recovery(
            registry.repository_root,
            export.recovery,
            path,
            export.path,
            (export.sha256, export.bytes),
        )
        return observed.status == "recoverable"
    return False


class NativeExport(TypedDict):
    ref: dict[str, str]
    path: str
    sha256: str
    bytes: int
    format: str


class NativeExportCatalog(TypedDict):
    schemaVersion: Literal[2]
    byRef: dict[str, NativeExport]
    byPath: dict[str, list[str]]


def export_native_catalog(
    repo: Path,
    *,
    registry: AssetRegistry | None = None,
    admission: LibraryAdmission | None = None,
) -> NativeExportCatalog:
    """Stage compiler identities. Keep unverified paths visible without supplying their bytes."""
    if registry is None:
        registry = AssetRegistry.load(repo)
    native = _native_exports(registry)
    aliases = (
        {row.ref.key: path for path, row in admission.paths.items() if row.ref} if admission else {}
    )
    by_ref: dict[str, NativeExport] = {}
    by_path: dict[str, list[str]] = {}
    for path, entries in sorted(native.items()):
        for ref, export in entries:
            alias = aliases.get(ref.key, path)
            if not alias:
                continue
            # Unverified declarations must not masquerade as retained media.
            refs = by_path.setdefault(alias, [])
            if (
                not export.sha256
                or not export.bytes
                or not _available_native_export(registry, alias, export)
            ):
                continue
            key = ref.key
            if key in by_ref:
                raise AssetKitError(f"Ambiguous Gallery native export: {key}")
            by_ref[key] = {
                "ref": ref.to_dict(),
                "path": alias,
                "sha256": export.sha256,
                "bytes": export.bytes,
                "format": export.format,
            }
            refs.append(key)
    return {"schemaVersion": 2, "byRef": by_ref, "byPath": by_path}


def read_library_admission(
    repo: Path,
    registry: AssetRegistry | None = None,
    *,
    verify_storage: bool = False,
) -> LibraryAdmission:
    """Check exact package references before projecting the catalog dependencies."""
    admission = LibraryAdmission.model_validate(_document(repo, ADMISSION))
    if registry is None:
        registry = AssetRegistry.load(repo)
    _bind_admission(registry, admission, verify_storage=verify_storage)
    return admission


def _bind_admission(
    registry: AssetRegistry, admission: LibraryAdmission, *, verify_storage: bool
) -> None:
    native = _native_exports(registry)
    for path, row in admission.paths.items():
        source_path(path)
        if row.ref is None:
            if path in native:
                raise AssetKitError(f"Gallery native export requires an exact package ref: {path}")
            continue
        resolved = registry.resolve_export(row.ref.asset, row.ref.revision, row.ref.export)
        if (
            resolved is None
            or PurePosixPath(resolved[0].source_manifest or "").name != "asset.record.json"
        ):
            raise AssetKitError(f"Gallery ref requires a declared package export: {path}")
        _, _, export = resolved
        if (export.sha256, export.bytes) != (row.sha256, row.bytes) or (
            path in native and all(ref != row.ref for ref, _ in native[path])
        ):
            raise AssetKitError(f"Gallery package ref differs from the exact Library file: {path}")
        if export.path != path:
            # Issued aliases can survive a move of a package with strict ownership.
            registry.require_export(row.ref, expected=BytePin(sha256=row.sha256, bytes=row.bytes))
        if verify_storage and not _available_native_export(registry, path, export):
            raise AssetKitError(f"Gallery native export storage is {export.storage_status}: {path}")


def retained_delivery_glbs(repo: Path) -> dict[str, tuple[str, int]]:
    """Allow an exact delivered legacy GLB to stay discoverable after local retirement."""
    if not all(
        repo_file(repo, path, exists=False).exists() for path in (ADMISSION, DELIVERY_INDEX)
    ):
        return {}
    indexed = defaultdict(list)
    for row in _document(repo, DELIVERY_INDEX)["assets"]:
        if "path" in row:
            indexed[row["path"]].append(row)
    claims = {}
    for path, raw in _document(repo, ADMISSION)["paths"].items():
        parts = PurePosixPath(path).parts
        if (
            len(parts) != 5
            or parts[0] != "models"
            or parts[2] != "exports"
            or not parts[-1].endswith(".glb")
        ):
            continue
        disposition = raw.get("disposition")
        if not isinstance(disposition, dict) or disposition.get("kind") != "delivery-only":
            continue
        source_path(path)
        row = Admission.model_validate(raw)
        matches = indexed[path]
        asset = matches[0] if len(matches) == 1 else {}
        if (
            asset.get("deliveryOnly") is not True
            or asset.get("mediaType") != "model/gltf-binary"
            or asset.get("name") != parts[-1]
            or claim_identity(asset) != (row.sha256, row.bytes)
            or any(asset.get(flag) is True for flag in ("localOnly", "private", "restricted"))
        ):
            raise AssetKitError(
                f"Legacy delivery-only GLB differs from the public identity: {path}"
            )
        repo_file(repo, disposition["evidence"])
        repo_file(repo, path, exists=False)
        claims[path] = (row.sha256, row.bytes)
    return claims


def _check_dispositions(repo: Path, admission: LibraryAdmission) -> None:
    delivery_only = {
        (asset["path"], asset["sha256"], asset["bytes"])
        for asset in _document(repo, DELIVERY_INDEX)["assets"]
        if asset.get("deliveryOnly") is True
    }
    for path, row in admission.paths.items():
        disposition = row.disposition
        if disposition is None:
            continue
        repo_file(repo, disposition.evidence)
        if disposition.collection is not None and not archived_model(repo, path, row.to_dict()):
            raise AssetKitError(f"Missing Gallery archive declaration: {path}")
        if disposition.kind == "delivery-only":
            if (path, row.sha256, row.bytes) not in delivery_only:
                raise AssetKitError(
                    f"Gallery delivery-only file lacks an exact public entry: {path}"
                )
            continue
        if disposition.kind == "unavailable":
            if repo_file(repo, path, exists=False).exists():
                raise AssetKitError(f"Gallery unavailable export has a local file: {path}")
            continue
        if disposition.kind == "replay-only":
            _check_replay_source(repo, path, row, disposition.evidence)
        blob = verify(repo, path, row.sha256, row.bytes)
        if blob.status == "missing" and disposition.collection is not None:
            continue
        if blob.status not in {"verified", "pointer-match"}:
            raise AssetKitError(
                f"Gallery checkout differs from the Library admission ({blob.status}): {path}"
            )


def _check_replay_source(repo: Path, path: str, row: Admission, evidence: str) -> None:
    if PurePosixPath(evidence).name != "asset.record.json":
        raise AssetKitError(
            f"Gallery replay-only file needs its package source declaration: {path}"
        )
    _, assets = record_assets(_document(repo, evidence), evidence)
    members = PackagePaths(repo.resolve(), (repo / evidence).resolve().parent, frozenset())
    for owner in assets:
        used_sources = {
            source for revision in owner["revisions"] for source in revision.get("sourceIds", [])
        }
        for claim in owner.get("sources", []):
            if claim.get("sourceId") not in used_sources or claim.get("path") is None:
                continue
            member = members.member(claim["path"])
            if (member, claim.get("sha256"), claim.get("bytes")) == (path, row.sha256, row.bytes):
                return
    raise AssetKitError(f"Gallery replay-only file differs from its package source: {path}")


def _check_compiled_files(admission: LibraryAdmission, compiled: CompiledLibrary) -> None:
    readers: dict[str, set[LibraryReader]] = {}
    for item in compiled.files:
        declared = admission.paths.get(item.path)
        if declared is None:
            raise AssetKitError(f"Missing Gallery Library admission: {item.path}")
        if (item.sha256, item.bytes, item.unavailable) != (
            declared.sha256,
            declared.bytes,
            declared.unavailable,
        ):
            raise AssetKitError(
                f"Compiled Gallery Library identity or availability differs: {item.path}"
            )
        readers.setdefault(item.path, set()).add(item.reader)
    for path, declared in admission.paths.items():
        if readers.get(path) != set(declared.readers):
            raise AssetKitError(f"Compiled Gallery Library reader routes or roles differ: {path}")


def _selection_bindings(
    current: CurrentTeaching, admission: LibraryAdmission, registry: AssetRegistry
) -> dict[str, SelectionBinding]:
    expected: dict[str, SelectionBinding] = {}
    for selection, assessment in current.selected():
        path = selection.path
        declared = admission.paths.get(path)
        if declared is None or declared.ref is None:
            raise AssetKitError(
                f"Maintained Gallery selection requires an admitted package ref: {path}"
            )
        if (declared.sha256, declared.bytes) != (
            assessment.row["export"]["sha256"],
            assessment.row["export"]["bytes"],
        ):
            raise AssetKitError(f"Gallery admission differs from the maintained assessment: {path}")
        if selection.checkout_path:
            ref = declared.ref
            export = registry.resolve_export(ref.asset, ref.revision, ref.export)
            if export is None or export[2].path != selection.checkout_path:
                raise AssetKitError(
                    f"Retained teaching export differs from its package ref: {path}"
                )
        expected[path] = SelectionBinding(
            path=path,
            sha256=declared.sha256,
            bytes=declared.bytes,
            task_id=selection.task_id,
            family_id=selection.family_id,
            collection=selection.collection,
            ref=declared.ref,
            assessment_sha256=assessment.sha256,
        )
    return expected


def _check_compiled_selections(
    repo: Path, admission: LibraryAdmission, compiled: CompiledLibrary, registry: AssetRegistry
) -> None:
    expected = _selection_bindings(CurrentTeaching(repo), admission, registry)
    seen: set[str] = set()
    for item in compiled.selections:
        binding = expected.get(item.path)
        if (
            item.path in seen
            or binding is None
            or item.to_dict()
            != binding.model_dump(mode="json", by_alias=True, exclude={"ref", "assessment_sha256"})
        ):
            raise AssetKitError(
                f"Compiled Gallery selection differs from its maintained task: {item.path}"
            )
        seen.add(item.path)
    if missing := expected.keys() - seen:
        raise AssetKitError(
            f"Compiled Gallery is missing maintained selections: {', '.join(sorted(missing))}"
        )


def check_compiled_library(repo: Path, compiled: CompiledLibrary) -> None:
    """Validate the real compiler's observations before writing the candidate read models."""
    registry = AssetRegistry.load(repo)
    admission = read_library_admission(repo, registry, verify_storage=True)
    _check_compiled_files(admission, compiled)
    _check_dispositions(repo, admission)
    _check_compiled_selections(repo, admission, compiled, registry)


def prepare_library_bindings(
    repo: Path, *, registry: AssetRegistry | None = None, planning: bool = False
) -> dict[str, Any]:
    """Resolve Gallery admissions and maintained tasks for the isolated compiler."""
    if registry is None:
        registry = AssetRegistry.load(repo)
    if planning:
        admission = LibraryAdmission.model_validate(_document(repo, ADMISSION))
        checkout_paths = {}
        selections = {}
    else:
        admission = read_library_admission(repo, registry, verify_storage=True)
        _check_dispositions(repo, admission)
        current = CurrentTeaching(repo)
        checkout_paths = dict(current.retained_files)
        selections = _selection_bindings(current, admission, registry)
        for alias, row in admission.paths.items():
            if ref := row.ref:
                resolved = registry.resolve_export(ref.asset, ref.revision, ref.export)
                assert resolved is not None  # Admission has already bound the ref.
                path = resolved[2].path
                if alias in checkout_paths and checkout_paths[alias] != path:
                    raise AssetKitError(f"Conflicting Gallery checkout paths for {alias}")
                if path and path != alias:
                    checkout_paths[alias] = path
    return {
        **export_native_catalog(repo, registry=registry, admission=admission),
        "admission": {path: row.to_dict() for path, row in admission.paths.items()},
        "selections": {path: row.to_dict() for path, row in selections.items()},
        "checkoutPaths": checkout_paths,
    }


def plan_library_admission(repo: Path, compiled: CompiledLibrary) -> LibraryAdmission:
    """Derive a candidate snapshot from the compiler and owners; keep authored exceptions."""
    current = _document(repo, ADMISSION)["paths"]
    retained = {path: row for path, row in current.items() if "disposition" in row}
    observed: dict[str, list[CompiledReader]] = defaultdict(list)
    for item in compiled.files:
        observed[item.path].append(item)
    if stale := retained.keys() - observed.keys():
        raise AssetKitError(
            f"Remove retired Gallery dispositions before refreshing: {', '.join(sorted(stale))}"
        )
    registry = AssetRegistry.load(repo)
    native = _native_exports(registry)
    proposed: dict[str, Admission] = {}
    for path, matches in sorted(observed.items()):
        source_path(path)
        file = matches[0]
        retained_row = retained.get(path, {})
        refs = [
            ref
            for ref, export in native.get(path, [])
            if (export.sha256, export.bytes) == (file.sha256, file.bytes)
        ]
        if native.get(path) and not refs:
            raise AssetKitError(
                f"Gallery compiler identity differs from the native package: {path}"
            )
        old_ref = current.get(path, {}).get("ref")
        if not refs and old_ref:
            # An issued alias can outlive the checkout path of its referenced export.
            refs = [ExportRef.from_json(old_ref, context=path)]
        if len(refs) > 1:
            refs = [ref for ref in refs if ref.to_dict() == old_ref]
            if not refs:
                raise AssetKitError(
                    f"Gallery path has multiple package owners; declare its exact ref: {path}"
                )
        if refs and retained_row:
            raise AssetKitError(
                f"Remove retained disposition before admitting its native package export: {path}"
            )
        if not refs and not retained_row:
            raise AssetKitError(
                f"Gallery path needs a native export or authored retained disposition: {path}"
            )
        readers = tuple(
            sorted(
                {item.reader for item in matches},
                key=lambda item: (item.family, item.route, item.role),
            )
        )
        proposed[path] = Admission(
            sha256=file.sha256,
            bytes=file.bytes,
            readers=readers,
            ref=next(iter(refs), None),
            disposition=retained_row.get("disposition"),
            entry_id=retained_row.get("entryId"),
            unavailable=file.unavailable,
        )
    admission = LibraryAdmission(schema_version=2, paths=proposed)
    _check_compiled_files(admission, compiled)
    _bind_admission(registry, admission, verify_storage=True)
    _check_dispositions(repo, admission)
    _check_compiled_selections(repo, admission, compiled, registry)
    return admission


def main() -> None:
    try:
        compiled = CompiledLibrary.model_validate(
            json.load(sys.stdin, object_pairs_hook=unique_keys)
        )
        if sys.argv[1:] == ["--plan"]:
            plan = plan_library_admission(Path.cwd(), compiled)
            print(encode_ledger(plan.to_dict(), "paths"), end="")
        else:
            check_compiled_library(Path.cwd(), compiled)
    except (AssetKitError, KeyError, ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
