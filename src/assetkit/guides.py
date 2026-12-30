"""Exact regional study inputs for impact queries, including metadata-only checkouts."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from med_assets.artifacts import unique_keys

from .blobs import safe_path
from .delivery import Consumer, Pin
from .errors import AssetKitError
from .models import AssetModel
from .registry import AssetRegistry, ExportRef

BINDINGS = "reviews/ultrasound/guide-bindings.json"
SELECTION = "packages/ultrasound-runtime/regional/guided-studies.json"
LEARNER = "sites/workbench/delivery/candidate-lock.json"

type Digest = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]
type Role = Literal["regional-source", "acquisition", "display", "contact"]


class Member(AssetModel):
    """A field in the study. Unmatched derived geometry has no invented native ref."""

    role: Role
    part: str = Field(min_length=1)
    sha256: Digest
    ref: ExportRef | None = None


class Scope(AssetModel):
    """Presets sharing this exact set of member observations."""

    presets: tuple[str, ...] = Field(min_length=1)
    members: tuple[Member, ...] = Field(min_length=1)


class Target(AssetModel):
    volume: str
    patch: str | None = None


class Region(AssetModel):
    title: str
    targets: dict[str, Target] = Field(min_length=1)
    scopes: tuple[Scope, ...] = Field(min_length=1)


class GuideBindings(AssetModel):
    version: Literal[1]
    study: Digest
    learner: Digest
    filling: Digest
    valves: tuple[Member, ...] = Field(min_length=1)
    regions: dict[str, Region] = Field(min_length=1)


def _read(repo: Path, path: str):
    return json.loads(safe_path(repo, path).read_bytes(), object_pairs_hook=unique_keys)


def read_guides(repo: Path) -> GuideBindings | None:
    if not any((repo / p).exists() for p in (SELECTION, LEARNER, BINDINGS)):
        return None
    try:
        doc = GuideBindings.model_validate(_read(repo, BINDINGS))
        if (
            doc.study != _read(repo, SELECTION)["cardiac"]
            or doc.filling != _read(repo, SELECTION)["filling"]
            or doc.learner != _read(repo, LEARNER)["study"]
        ):
            raise AssetKitError("Guides bindings differ from the selected study or learner lock")
        return doc
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise AssetKitError(f"Invalid Guides bindings in {BINDINGS}: {exc}") from exc


def mesh_index(registry: AssetRegistry) -> dict[str, list[ExportRef]]:
    by_hash = defaultdict(list)
    for asset, rev, export in registry.iter_exports():
        if export.format == "mesh" and export.sha256:
            by_hash[export.sha256].append(
                ExportRef(asset=asset.id, revision=rev.id, export=export.id)
            )
    return by_hash


def match(refs: list[ExportRef], region: str, part: str) -> ExportRef | None:
    if not refs:
        return None
    if len(refs) == 1:
        return refs[0]
    # The two maternal torso pins share one physical path. The early and first
    # visit declarations name the corresponding export in each region.
    if (
        {r.key for r in refs}
        == {
            "anatomy:authored:pregnancy-first@early-torso-r02:torso",
            "anatomy:authored:pregnancy-first@r03:torso",
        }
        and part == "torso"
        and region in {"pregnancy-early", "pregnancy-first"}
    ):
        revision = "early-torso-r02" if region == "pregnancy-early" else "r03"
        return next(r for r in refs if r.revision == revision)
    # cardiac_candidate.revise_region installs the r02 assembly as a unit.
    # Its septum happens to be byte-identical to the earlier comparison.
    if (
        region == "pregnancy-mid"
        and part == "ventricular-septum"
        and {r.key for r in refs}
        == {
            "anatomy:authored:pregnancy-mid@cardiac-parts-r01:ventricular-septum",
            "anatomy:authored:pregnancy-mid@cardiac-parts-r02:ventricular-septum",
        }
    ):
        return next(r for r in refs if r.revision == "cardiac-parts-r02")
    raise AssetKitError(f"Ambiguous Guides member {region}/{part}: {[r.key for r in refs]}")


def _inputs(
    region_id: str, region: Region, registry: AssetRegistry, index: dict[str, list[ExportRef]]
) -> tuple[Pin, ...]:
    locations: dict[tuple[ExportRef, Role], set[str]] = defaultdict(set)
    names: dict[tuple[ExportRef, Role], set[str]] = defaultdict(set)
    seen: set[Member] = set()
    covered = set()
    for scope in region.scopes:
        presets = set(scope.presets)
        if len(presets) != len(scope.presets) or not presets <= region.targets.keys():
            raise AssetKitError(f"Invalid Guides preset group in {region_id}")
        for member in scope.members:
            if member in seen:
                raise AssetKitError(f"Repeated Guides member in {region_id}: {member.part}")
            seen.add(member)
            if member.role == "regional-source":
                covered.update(presets)
            ref = match(index.get(member.sha256, []), region_id, member.part)
            if ref != member.ref:
                raise AssetKitError(f"Changed Guides binding: {region_id}/{member.part}")
            if ref:
                locations[ref, member.role].update(presets)
                names[ref, member.role].add(member.part)
    if covered != region.targets.keys():
        raise AssetKitError(f"Incomplete Guides source coverage in {region_id}")

    pins = []

    def add(
        ref: ExportRef, stage: Role | Literal["upstream"], labels: set[str], presets: set[str]
    ) -> None:
        bound = registry.require_export(ref)
        pins.append(
            Pin(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                sha256=bound.pin.sha256,
                stage=stage,
                contexts=tuple(sorted(labels)),
                presets=tuple(sorted(presets)),
            )
        )

    # Follow the declared recipe graph. Prior acquisition records are evidence,
    # not current geometry inputs. Never charge source meshes as player bytes.
    parents: dict[ExportRef, set[str]] = defaultdict(set)
    pending: list[ExportRef] = []
    for (ref, role), presets in locations.items():
        add(ref, role, names[ref, role], presets)
        if role != "acquisition":
            pending.append(ref)
    visited = set()
    while pending:
        ref = pending.pop()
        if ref in visited:
            continue
        visited.add(ref)
        match_row = registry.resolve_export(ref.asset, ref.revision, ref.export)
        if match_row is None:
            raise AssetKitError(f"Missing Guides upstream {ref.key}")
        for parent in match_row[1].upstream:
            parents[parent].add(ref.key)
            pending.append(parent)
    for ref, children in parents.items():
        add(ref, "upstream", children, set())
    return tuple(pins)


def guide_consumers(repo: Path, registry: AssetRegistry | None) -> Iterable[Consumer]:
    guides = read_guides(repo)
    if guides is None:
        return
    registry = registry or AssetRegistry.load(repo)
    index = mesh_index(registry)
    valves = []
    for member in guides.valves:
        ref = member.ref
        if (
            not ref
            or member.role != "display"
            or match(index.get(member.sha256, []), "pregnancy-mid", member.part) != ref
        ):
            raise AssetKitError(f"Changed filling companion: {member.part}")
        valves.append(
            Pin(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                sha256=member.sha256,
                stage=member.role,
                contexts=(member.part,),
            )
        )
    yield Consumer(
        id="guides:filling",
        title="Fetal heart · filling control",
        owner_path=BINDINGS,
        kind="lesson-stop",
        pins=tuple(valves),
    )
    for name, region in guides.regions.items():
        yield Consumer(
            id=f"guides:{name}",
            title=region.title,
            kind="lesson-stop",
            owner_path=BINDINGS,
            pins=_inputs(name, region, registry, index),
        )
