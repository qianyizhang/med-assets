"""Deterministic, read-only preview of an explicitly mapped v1 package migration."""

from __future__ import annotations

import json
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Any

from med_assets.artifacts import claim_identity, declared_identity, source_path, unique_keys

from .blobs import safe_path
from .discovery import SKIP_DIRS, manifests
from .errors import AssetKitError
from .package_records import RECORD, record_assets
from .recovery import parse_recovery
from .registry import AssetRegistry, ExportRef, ref_byte_pin

# Conversions are intentionally explicit. A newly encountered structure needs a mapping.
_FIELDS = {
    "asset": "schemaVersion assetId title kind status owner concepts sources parts revisions exports uses unresolved artifacts retirement",
    "asset.concepts[]": "conceptId role label status evidencePath",
    "asset.sources[]": "sourceId title sourceType subject license unresolved evidence path sha256 bytes doi url limitations recovery record revision rightsStatus attributionStatus atlasInput externalMember",
    "asset.sources[].evidence[]": "path sha256 bytes",
    "asset.parts[]": "partId label registration selectors conceptIds sourcePath sourceFrame frame registrationEvidence transformEvidence",
    "asset.revisions[]": "revisionId status recipe recipeEvidence frame sourceIds partIds exports qualifications branchSeparation",
    "asset.revisions[].recipeEvidence": "path sha256 bytes",
    "asset.revisions[].frame": "convention units axes evidence unresolved case sweep sweeps slot millimetresPerUnit blenderToGlb",
    "asset.revisions[].exports[]": "id path format sha256 bytes triangles partIds role variant frame voxelGrid",
    "asset.revisions[].exports[].voxelGrid": "case rasMmFromVoxel shape",
    "asset.artifacts[]": "artifactId path bytes sha256 role limitations verification evidence coordinates",
    "asset.artifacts[].evidence[]": "path bytes sha256",
    "asset.exports[]": "id path format sha256 bytes triangles partIds role variant identityBasis",
    "asset.sources[].url": "url bytes sha256",
    "asset.sources[].atlasInput": "file bytes sha256",
    "asset.parts[].registrationEvidence": "path sha256 bytes",
    "asset.revisions[].frame.blenderToGlb": "axes metresPerUnit",
    "asset.revisions[].branchSeparation": "left right",
    "asset.revisions[].branchSeparation.left": "adjustedZRangeMm interbranchClearanceMm maximumCenterShiftMm transitionMm",
    "asset.revisions[].branchSeparation.right": "adjustedZRangeMm interbranchClearanceMm maximumCenterShiftMm transitionMm",
    "asset.artifacts[].coordinates": "axes evidence phase units",
    "asset.uses[]": "bytes consumerId exportPath partIds requirementIds revisionId sha256 status useId",
    "asset.sources[].recovery": "kind collection member route",
}
_FIELDS["asset.revisions[].exports[].frame"] = _FIELDS["asset.revisions[].frame"]


def _unmapped(value: Any, shape: str, context: str, issues: list[str]) -> None:
    if isinstance(value, dict):
        allowed = _FIELDS.get(shape, "").split()
        if not allowed and not value:
            issues.append(f"Unmapped object {context}")
        for key, item in sorted(value.items()):
            if key not in allowed:
                issues.append(f"Unmapped field {context}.{key}")
            else:
                _unmapped(item, f"{shape}.{key}", f"{context}.{key}", issues)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _unmapped(item, shape + "[]", f"{context}[{index}]", issues)


@dataclass
class _Preview:
    repo: Path
    mapping: dict[str, Any]
    registry: AssetRegistry | None
    owners: frozenset[Path]
    issues: list[str] = field(default_factory=list)

    def relocated(self, path: Path) -> Path:
        for before, after in self.mapping.get("moves", {}).items():
            if path.is_relative_to(before):
                return Path(source_path(after)) / path.relative_to(source_path(before))
        return path

    def within(self, path: Path, owner: Path, context: str) -> str:
        safe_path(self.repo, path.as_posix())
        nested = sorted(
            scope
            for scope in self.owners
            if scope != owner and scope.is_relative_to(owner) and path.is_relative_to(scope)
        )
        if nested:
            self.issues.append(f"Ambiguous owner for {path} at {context}: {owner} and {nested[-1]}")
        return path.relative_to(owner).as_posix()

    def member(self, path: str, owner: Path, context: str) -> str | dict[str, str]:
        original = Path(source_path(path))
        located = self.relocated(original)
        if located.is_relative_to(owner) and located != owner:
            return self.within(located, owner, context)
        if locator := self.mapping.get("assetMembers", {}).get(path):
            if self.registry is None or (asset := self.registry.get(locator["asset"])) is None:
                self.issues.append(f"Unknown ancillary owner at {path}")
            elif self.within(original, Path(asset.owner_dir), context) != locator["member"]:
                self.issues.append(f"Ancillary member differs from original path {path}")
            return locator
        scopes = [Path(source_path(value)) for value in self.mapping.get("sharedOwners", [])]
        matches = [
            scope for scope in scopes if original.is_relative_to(scope) and original != scope
        ]
        if len(matches) == 1:
            if any(matches[0].is_relative_to(scope) for scope in self.owners):
                self.issues.append(f"Shared file owner enters a governed package: {matches[0]}")
            return {
                "owner": matches[0].as_posix(),
                "member": self.within(original, matches[0], context),
            }
        self.issues.append(
            f"{'Ambiguous owner' if matches else 'Unmapped path'} {path} at {context}"
        )
        return path

    def update_producer(self, row: dict[str, Any]) -> None:
        path = row.get("path")
        if isinstance(path, str) and (change := self.mapping.get("producerPins", {}).get(path)):
            digest, size = declared_identity(self.repo, path)
            if [row.get("sha256"), row.get("bytes")] != change["before"] or [
                digest,
                size,
            ] != change["after"]:
                self.issues.append(f"Producer pin differs from approved change for {path}")
            else:
                row["sha256"] = digest
                if "bytes" in row:
                    row["bytes"] = size

    def evidence(self, row: dict[str, Any], owner: Path, context: str) -> None:
        path = row["path"]
        self.update_producer(row)
        if historical := self.mapping.get("historicalEvidence", {}).get(path):
            file = str(Path(historical["owner"]) / historical["member"])
            if declared_identity(self.repo, file)[0] != row.get("sha256"):
                self.issues.append(f"Historical evidence differs for {path}")
            row["path"] = historical
            return
        if pin := self.mapping.get("evidenceRepins", {}).get(path):
            digest, size = declared_identity(self.repo, path)
            if (
                set(pin) != {"before", "after"}
                or row.get("sha256") != pin["before"]
                or digest != pin["after"]
                or row.get("bytes", size) != size
            ):
                self.issues.append(f"Evidence repin differs from recorded inputs for {path}")
            else:
                row["sha256"] = digest
        row["path"] = self.member(path, owner, context)

    def asset(self, source: dict[str, Any], owner: Path, old_owner: Path) -> dict[str, Any]:
        row = deepcopy(source)
        context = row["assetId"]
        _unmapped(row, "asset", context, self.issues)
        if row.get("retirement") is not None:
            self.issues.append(f"Unmapped retirement decision for {context}")
        row.pop("schemaVersion", None)
        declared_owner = row.pop("owner", None)
        if declared_owner not in (None, old_owner.as_posix()):
            self.issues.append(f"Ambiguous owner {declared_owner} for {context} in {old_owner}")

        for item in row.get("sources", []):
            source_id = item["sourceId"]
            old_path = item.get("path")
            self.update_producer(item)
            if ref := self.mapping.get("sourceRefs", {}).get(old_path):
                identity = ExportRef.from_json(ref, context=source_id)
                pin = ref_byte_pin(item, source_id)
                target = (
                    self.registry.require_export(identity, expected=pin) if self.registry else None
                )
                if pin is None or target is None or target.local_path != self.repo / old_path:
                    self.issues.append(
                        f"Reference mapping differs from pinned source {source_id} at {old_path}"
                    )
                if declared := item.pop("record", None):
                    provider = self.registry.get(identity.asset) if self.registry else None
                    if not provider or provider.source_manifest != declared:
                        self.issues.append(
                            f"Conflicting source declaration {declared} for {source_id}"
                        )
                item.pop("path")
                item["ref"] = ref
                provider = self.registry.get(identity.asset) if self.registry else None
                if provider and "evidence" in item:
                    item["evidence"] = [
                        e for e in item["evidence"] if e["path"] != provider.source_manifest
                    ]
            elif old_path is not None:
                item["path"] = self.member(old_path, owner, source_id)
            if locator := self.mapping.get("sourceRecoveries", {}).get(source_id):
                if "recovery" in item and item["recovery"] != locator:
                    self.issues.append(f"Conflicting recovery locator for {source_id}")
                item["recovery"] = locator
            if "recovery" in item:
                digest, _ = claim_identity(item | {"path": source_id})
                parse_recovery(item["recovery"], source_id, sha256=digest)
            for evidence in item.get("evidence", []):
                self.evidence(evidence, owner, source_id)

        for part in row.get("parts", []):
            if path := part.get("sourcePath"):
                if ref := self.mapping.get("partRefs", {}).get(path):
                    identity = ExportRef.from_json(ref, context=context)
                    if (
                        self.registry is None
                        or self.registry.require_export(identity).local_path != self.repo / path
                    ):
                        self.issues.append(f"Part ref differs from source {path}")
                    del part["sourcePath"]
                    part["sourceRef"] = ref
                else:
                    part["sourcePath"] = self.member(path, owner, context)
            if evidence := part.get("registrationEvidence"):
                self.evidence(evidence, owner, context)
        for concept in row.get("concepts", []):
            if isinstance(concept, dict) and (path := concept.get("evidencePath")):
                concept["evidencePath"] = self.member(path, owner, context)
        for use in row.get("uses", []):
            if path := use.get("exportPath"):
                use["exportPath"] = self.within(Path(path), owner, context)

        external = self.mapping.get("externalArtifacts", {})
        artifacts = row.get("artifacts", [])
        for artifact in list(artifacts):
            if addition := external.get(artifact["path"]):
                artifacts.remove(artifact)
                source = artifact | addition
                if "recovery" in source:
                    del source["path"]
                else:
                    source["path"] = self.member(source["path"], owner, context)
                for evidence in source.get("evidence", []):
                    self.evidence(evidence, owner, context)
                row["sources"].append(source)
        for artifact in artifacts:
            self.update_producer(artifact)
            path = Path(source_path(artifact["path"]))
            if not path.is_relative_to(owner) or path == owner:
                self.issues.append(
                    f"Artifact {path} is outside proposed owner {owner} for {context}"
                )
            else:
                artifact["path"] = self.within(path, owner, context)
            if path := artifact.get("coordinates", {}).get("evidence"):
                artifact["coordinates"]["evidence"] = self.member(path, owner, context)
            for evidence in artifact.get("evidence", []):
                evidence["path"] = self.member(evidence["path"], owner, context)

        def frame_paths(entry):
            frame = entry.get("frame", {})
            if evidence := frame.get("evidence"):
                frame["evidence"] = self.member(evidence, owner, context)

        def exports(rows):
            for export in rows:
                frame_paths(export)
                claim_identity(export)
                path = self.relocated(Path(source_path(export.pop("path"))))
                if not path.is_relative_to(owner) or path == owner:
                    self.issues.append(
                        f"Export {path} is outside proposed owner {owner} for {context}"
                    )
                    continue
                export["localPath"] = self.within(path, owner, context)

        for revision in row.get("revisions", []):
            if recipe := revision.get("recipe"):
                path = Path(source_path(recipe))
                if not (self.repo / path).is_file():
                    path = old_owner / path
                if replacement := self.mapping.get("ownedRecipes", {}).get(context, {}).get(recipe):
                    path = owner / source_path(replacement)
                path = self.relocated(path)
                if path.is_relative_to(owner) and path != owner:
                    revision["recipe"] = self.within(path, owner, context)
                else:
                    self.issues.append(
                        f"Recipe {path} is outside proposed owner {owner} for {context}"
                    )
            if evidence := revision.get("recipeEvidence"):
                self.evidence(evidence, owner, context)
            frame_paths(revision)
            exports(revision.get("exports", []))
        exports(row.get("exports", []))
        return row


def _unused_overrides(
    repo: Path, mapping: dict[str, Any], targets: dict[str, list], registry: AssetRegistry | None
) -> list[str]:
    """Account for explicit replacements in both proposed and previously installed results."""
    names = ("sourceRefs", "sourceRecoveries", "evidenceRepins")
    unused = {name: set(mapping.get(name, {})) for name in names}
    for target, assets in targets.items():
        for asset in assets:
            for source in asset.get("sources", []):
                sid = source["sourceId"]
                if "recovery" in source and source["recovery"] == mapping.get(
                    "sourceRecoveries", {}
                ).get(sid):
                    unused["sourceRecoveries"].discard(sid)
                if registry and "ref" in source:
                    ref = ExportRef.from_json(source["ref"], context=sid)
                    local = registry.require_export(ref).local_path
                    if local:
                        original = local.relative_to(repo).as_posix()
                        if mapping.get("sourceRefs", {}).get(original) == source["ref"]:
                            unused["sourceRefs"].discard(original)
            evidence_rows = [
                entry for source in asset.get("sources", []) for entry in source.get("evidence", [])
            ]
            evidence_rows.extend(
                revision["recipeEvidence"]
                for revision in asset.get("revisions", [])
                if "recipeEvidence" in revision
            )
            for evidence in evidence_rows:
                path = evidence["path"]
                if isinstance(path, dict):
                    if "asset" in path:
                        provider = registry.get(path["asset"]) if registry else None
                        if provider is None:
                            continue
                        scope = provider.owner_dir
                    else:
                        scope = path["owner"]
                    original = (Path(scope) / path["member"]).as_posix()
                else:
                    original = (Path(target).parent / path).as_posix()
                repin = mapping.get("evidenceRepins", {}).get(original)
                if (
                    repin
                    and set(repin) == {"before", "after"}
                    and repin["after"] == evidence.get("sha256")
                ):
                    unused["evidenceRepins"].discard(original)
    return [f"Unmapped {name} entry: {key}" for name in names for key in sorted(unused[name])]


def _result_hash(document: dict[str, Any]) -> str:
    raw = json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def preview_package_migration(repo: Path, mapping: dict[str, Any]) -> dict[str, Any]:
    repo = repo.resolve()
    issues: list[str] = []
    for key in sorted(
        mapping.keys()
        - {
            "packages",
            "sharedOwners",
            "sourceRefs",
            "sourceRecoveries",
            "evidenceRepins",
            "assetMembers",
            "partRefs",
            "historicalEvidence",
            "producerPins",
            "moves",
            "externalArtifacts",
            "ownedRecipes",
        }
    ):
        issues.append(f"Unmapped migration field {key}")

    owners: dict[str, list[str]] = defaultdict(list)
    documents = {}
    for path in manifests(repo, RECORD):
        relative = path.relative_to(repo).as_posix()
        try:
            raw = path.read_bytes()
            doc = json.loads(raw, object_pairs_hook=unique_keys)
            version, rows = record_assets(doc, relative)
        except (ValueError, OSError) as exc:
            issues.append(f"{relative}: {exc}")
            continue
        documents[relative] = version, rows, sha256(raw).hexdigest(), doc
        for row in rows:
            owners[row["assetId"]].append(relative)
    for asset_id, records in sorted(owners.items()):
        if len(records) > 1:
            issues.append(f"Ambiguous owner for {asset_id}: {', '.join(records)}")
    groups = sorted(mapping["packages"], key=lambda item: item["target"])
    retired = {
        source_path(path)
        for group in groups
        for path in group["records"]
        if path != group["target"]
    }
    planned_owners = frozenset(
        Path(path).parent
        for path in (documents.keys() - retired)
        | {source_path(group["target"]) for group in groups}
    )
    registry = None
    if not issues and any(mapping.get(key) for key in ("sourceRefs", "assetMembers", "partRefs")):
        try:
            registry = AssetRegistry.discover(repo)
        except AssetKitError as exc:
            issues.append(str(exc))
    preview = _Preview(repo, mapping, registry, planned_owners, issues)
    writes = {}
    targets = {}
    retires = {}
    inputs = {}
    seen = set()
    for group in groups:
        for key in sorted(group.keys() - {"target", "records", "assetIds", "resultSha256"}):
            issues.append(f"Unmapped migration field {group['target']}.{key}")
        target = source_path(group["target"])
        records = sorted(source_path(path) for path in group["records"])
        if (
            not records
            or len(set(records)) != len(records)
            or seen.intersection([target, *records])
            or any(Path(path).name != RECORD for path in [target, *records])
        ):
            issues.append(f"Ambiguous package mapping for {target}: {records}")
            continue
        seen.update([target, *records])
        safe_path(repo, target)
        if SKIP_DIRS.intersection(Path(target).parent.parts):
            issues.append(f"Destination excluded from package discovery: {target}")
            continue
        if target in documents and documents[target][0] == 2:
            if _result_hash(documents[target][3]) != group.get("resultSha256"):
                issues.append(f"Existing v2 destination differs from reviewed result: {target}")
            else:
                targets[target] = documents[target][1]
            if any(path in documents for path in records if path != target):
                issues.append(f"Legacy records still coexist with v2 destination {target}")
            if group.get("assetIds") and set(group["assetIds"]) != {
                row["assetId"] for row in documents[target][1]
            }:
                issues.append(f"Existing v2 destination has different assets: {target}")
            continue
        if target in documents and target not in records:
            issues.append(f"Destination has an existing owner: {target}")
            continue
        assets = []
        for relative in records:
            if relative not in documents or documents[relative][0] != 1:
                issues.append(f"Expected a v1 record at {relative}")
                continue
            try:
                (row,) = documents[relative][1]
                assets.append(preview.asset(row, Path(target).parent, Path(relative).parent))
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                issues.append(f"Unmapped declaration in {relative}: {exc}")
            inputs[relative] = documents[relative][2]
            if relative != target:
                retires[relative] = inputs[relative]
        if group.get("assetIds") and set(group["assetIds"]) != {row["assetId"] for row in assets}:
            issues.append(f"Proposed v2 destination has different assets: {target}")
        targets[target] = assets
        writes[target] = {"schemaVersion": 2, "assets": assets}
        if "resultSha256" in group and group["resultSha256"] != _result_hash(writes[target]):
            issues.append(f"Proposed v2 destination differs from reviewed result: {target}")
    issues.extend(_unused_overrides(repo, mapping, targets, registry))
    return {
        "issues": sorted(issues),
        "inputs": inputs,
        "writes": writes if not issues else {},
        "retires": retires if not issues else {},
    }
