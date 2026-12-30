"""Repository workspace and typed results for cross-module asset queries."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any, Literal

from assetkit.readers import read_consumers

from .curation import (
    CurationStore,
    ExportReview,
    GalleryProjection,
    Qualification,
    QualificationStatus,
    R2SyncItem,
    Review,
    Selection,
)
from .delivery import (
    BudgetPolicy,
    Consumer,
    DeliveryGraph,
    EconomyReport,
    ImpactResult,
    ResolveResult,
    RuntimeBundle,
)
from .errors import AssetKitError
from .inventory import InventoryReport, build_inventory
from .lifecycle import replay_index
from .models import AssetModel
from .recovery import RecoveryLocator
from .registry import AssetRegistry, CoordinateFrame, Part, Provenance, VoxelGrid
from .sweep_loads import SweepLoadBudgets
from .ultrasound_reviews import (
    LIVER_REVIEW_ID,
    UltrasoundReview,
    load_ultrasound_reviews,
)
from .vocab import ConceptGraph


class AssetSummary(AssetModel):
    id: str
    title: str
    kind: str
    owner_dir: str
    source_manifest: str | None = None
    revisions: tuple[str, ...] = ()
    status: str | None = None


class PartSummary(AssetModel):
    asset_id: str
    revision_id: str
    export_id: str
    export_path: str
    part_id: str
    label: str
    selectors: tuple[str, ...] = ()


class ConsumerSummary(AssetModel):
    id: str
    title: str
    kind: str
    owner_path: str


class FindResult(AssetModel):
    undeclared_files: tuple[dict[str, str], ...] = ()
    query: str
    assets: tuple[AssetSummary, ...] = ()
    parts: tuple[PartSummary, ...] = ()
    consumers: tuple[ConsumerSummary, ...] = ()


class AssetHeader(AssetModel):
    default_revision: str | None = None
    id: str
    title: str
    kind: str
    owner_dir: str
    source_manifest: str | None = None
    families: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()
    status: str | None = None


class ShowExportView(AssetModel):
    recovery: RecoveryLocator | None = None
    id: str
    path: str
    format: str
    role: str
    variant: str
    sha256: str | None = None
    bytes: int | None = None
    triangles: int | None = None
    storage_status: str
    parts: tuple[Part, ...] = ()
    voxel_grid: VoxelGrid | None = None
    frame: CoordinateFrame | None = None
    qualification: QualificationStatus


class ShowRevisionView(AssetModel):
    retention_reason: str | None = None
    release_version: str | None = None
    id: str
    status: str
    recipe: str | None = None
    provenance: Provenance
    capabilities: tuple[str, ...] = ()
    exports: tuple[ShowExportView, ...] = ()
    frame: CoordinateFrame | None = None


class TaskAdoptionView(AssetModel):
    use_id: str
    consumer_id: str
    revision_id: str
    export_path: str
    sha256: str | None = None
    part_ids: tuple[str, ...] = ()
    requirement_ids: tuple[str, ...] = ()
    adoption_status: str
    qualified: bool
    qualification_decisions: tuple[str, ...] = ()
    assessments: tuple[Review, ...] = ()


class ShowAssetResult(AssetModel):
    target: str
    found: Literal[True] = True
    status: Literal["ok"] = "ok"
    kind: Literal["asset"] = "asset"
    asset: AssetHeader
    revisions: tuple[ShowRevisionView, ...] = ()
    tasks: tuple[TaskAdoptionView, ...] = ()
    reviews: tuple[ExportReview, ...] = ()
    qualifications: tuple[Qualification, ...] = ()
    selections: tuple[Selection, ...] = ()


class ShowConsumerResult(AssetModel):
    target: str
    found: Literal[True] = True
    status: Literal["ok"] = "ok"
    kind: Literal["consumer"] = "consumer"
    consumer: Consumer


class ShowReviewResult(AssetModel):
    target: str
    found: Literal[True] = True
    status: Literal["ok"] = "ok"
    kind: Literal["review"] = "review"
    review: UltrasoundReview


class UnknownTargetResult(AssetModel):
    target: str
    found: Literal[False] = False
    status: Literal["unknown-target"] = "unknown-target"


ShowResult = ShowAssetResult | ShowConsumerResult | ShowReviewResult | UnknownTargetResult


@dataclass(frozen=True)
class Workspace:
    """Thin facade composing the bounded contexts for a repository checkout."""

    repository: Path
    vocab: ConceptGraph
    registry: AssetRegistry
    delivery: DeliveryGraph
    curation: CurationStore

    @classmethod
    def load(
        cls,
        repo: Path,
        *,
        inspect_glbs: bool = False,
        review_target: str | None = None,
        pending_record: tuple[str, dict[str, Any]] | None = None,
        strict_exports: bool = False,
    ) -> Workspace:
        root = repo.resolve()
        registry = AssetRegistry.load(
            root,
            inspect_glbs=inspect_glbs,
            pending_record=pending_record,
            strict_exports=strict_exports,
        )
        review_paths = (
            registry.match_target(review_target)[1] if review_target is not None else None
        )
        return cls(
            repository=root,
            vocab=ConceptGraph.load(root),
            registry=registry,
            delivery=read_consumers(root, registry=registry),
            curation=CurationStore.load(
                root,
                registry=registry,
                review_paths=review_paths,
            ),
        )

    def validate(self, *, strict_pins: bool = False) -> list[str]:
        self.vocab.validate()
        warnings = self.registry.validate(self.vocab)
        warnings.extend(self.delivery.validate(self.registry, strict_pins=strict_pins))
        self.curation.validate()
        return warnings

    @classmethod
    def check_contracts(cls, repo: Path) -> tuple[Workspace, list[str]]:
        """Validate package bytes or pointer identities and resolve governed readers."""
        workspace = cls.load(repo, strict_exports=True)
        from med_assets.teaching import ASSESSMENTS, CurrentTeaching

        from .registry import BytePin, ExportRef

        if (repo / ASSESSMENTS).is_file():
            for item, _ in CurrentTeaching(repo).selected():
                if item.pin is None:
                    raise AssetKitError("Missing selection pin")
                ref = ExportRef.from_json(item.ref, context=item.task_id)
                export = workspace.registry.require_export(ref, expected=BytePin(*item.pin))
                if export.local_path != repo.resolve() / (item.checkout_path or item.path):
                    raise AssetKitError(
                        f"Selection does not resolve the assessed export: {ref.key}"
                    )
        workspace.registry.validate_maintenance(
            {selection.export_path for selection in workspace.curation.selections}
        )
        return workspace, workspace.validate(strict_pins=True)

    def counts(self) -> dict[str, int]:
        return {
            "concepts": len(self.vocab.concepts),
            "conceptEdges": len(self.vocab.edges),
            **self.registry.counts(),
            **self.delivery.counts(),
            "reviews": len(self.curation.reviews),
            "qualifications": len(self.curation.qualifications),
            "adoptions": len(self.curation.adoptions),
            "selections": len(self.curation.selections),
        }

    def resolve(self, consumer_id: str, requirement_id: str | None = None) -> ResolveResult:
        return self.delivery.resolve(
            consumer_id, self.registry, self.vocab, self.curation, requirement_id
        )

    @cached_property
    def replay(self) -> dict[tuple[str, int], tuple[str, ...]]:
        return replay_index(self.repository)

    def impact(self, target: str) -> ImpactResult:
        matched = [
            (a, r, e)
            for a, r, e in self.registry.iter_exports()
            if target in {a.id, a.owner_dir, e.path, f"{a.id}@{r.id}:{e.id}"}
        ]
        extra = (
            load_ultrasound_reviews(self.repository, self.registry, exports=matched)
            if matched
            else ()
        )
        result = self.delivery.impact(target, self.registry, self.curation, extra_reviews=extra)
        matches = {
            f"{a.id}@{r.id}:{e.id}": paths
            for a, r, e in matched
            if e.sha256 and e.bytes and (paths := self.replay.get((e.sha256, e.bytes)))
        }
        return result.model_copy(update={"archive_matches": matches})

    def bundle(self, consumer_id: str) -> RuntimeBundle:
        return self.delivery.bundle_for(consumer_id, self.registry)

    def economy(self, policy: BudgetPolicy | None = None) -> EconomyReport:
        budgets = SweepLoadBudgets.read(self.repository) if policy is None else None
        return self.delivery.economy(self.registry, policy, sweep_load_budgets=budgets)

    def inventory(
        self,
        *,
        query: str | None = None,
        lifecycle: str | None = None,
        min_cluster_bytes: int = 0,
        cross_asset_only: bool = False,
    ) -> InventoryReport:
        return build_inventory(
            self.registry,
            self.delivery,
            query=query,
            lifecycle=lifecycle,
            min_cluster_bytes=min_cluster_bytes,
            cross_asset_only=cross_asset_only,
            repo=self.repository,
        )

    def compile_gallery(self) -> GalleryProjection:
        return self.curation.compile_gallery(self.registry, self.delivery)

    def plan_r2_sync(self) -> list[R2SyncItem]:
        return self.curation.plan_r2_sync(self.registry, self.delivery)

    def undeclared_files(self) -> list[dict[str, str]]:
        from .other_files import unregistered

        owned = {str(a.source_manifest) for a in self.registry.assets}
        owned.update(e.path for _, _, e in self.registry.iter_exports())
        return unregistered(self.repository, owned)

    def find(self, query: str) -> FindResult:
        """Discover assets, parts, or consumers matching a case-insensitive query."""
        needle = query.strip().lower()
        assets_hit: list[AssetSummary] = []
        parts_hit: list[PartSummary] = []
        consumers_hit: list[ConsumerSummary] = []

        for asset in self.registry.assets:
            haystack = " ".join(
                (asset.id, asset.title, asset.owner_dir, *asset.concepts, *asset.families)
            ).lower()
            if not needle or needle in haystack:
                assets_hit.append(
                    AssetSummary(
                        id=asset.id,
                        title=asset.title,
                        kind=asset.kind,
                        owner_dir=asset.owner_dir,
                        source_manifest=asset.source_manifest,
                        revisions=tuple(r.id for r in asset.revisions),
                        status=asset.status,
                    )
                )
            for rev in asset.revisions:
                for exp in rev.exports:
                    for part in exp.parts:
                        phay = " ".join(
                            (part.id, part.label, *part.selectors, *part.concepts)
                        ).lower()
                        if needle and needle in phay:
                            parts_hit.append(
                                PartSummary(
                                    asset_id=asset.id,
                                    revision_id=rev.id,
                                    export_id=exp.id,
                                    export_path=exp.path,
                                    part_id=part.id,
                                    label=part.label,
                                    selectors=part.selectors,
                                )
                            )

        for consumer in self.delivery.consumers:
            chay = " ".join(
                (consumer.id, consumer.title, consumer.kind, consumer.owner_path)
            ).lower()
            if not needle or needle in chay:
                consumers_hit.append(
                    ConsumerSummary(
                        id=consumer.id,
                        title=consumer.title,
                        kind=consumer.kind,
                        owner_path=consumer.owner_path,
                    )
                )

        return FindResult(
            query=query,
            assets=tuple(assets_hit),
            undeclared_files=tuple(
                row for row in self.undeclared_files() if needle in row["path"].lower()
            ),
            parts=tuple(parts_hit),
            consumers=tuple(consumers_hit),
        )

    def show(self, target: str) -> ShowResult:
        """Inspect a maintained asset (or consumer) with its exports, assessments, and decisions."""
        if target == LIVER_REVIEW_ID:
            reviews = load_ultrasound_reviews(self.repository, self.registry, target=target)
            if reviews:
                return ShowReviewResult(target=target, review=reviews[0])
            return UnknownTargetResult(target=target)
        matched_assets, _ = self.registry.match_target(target)
        if len(matched_assets) > 1:
            native_owners = {
                asset.id
                for asset in self.registry.assets
                if asset.id in matched_assets
                and asset.owner_dir == target
                and asset.source_manifest is not None
            }
            if len(native_owners) == 1:
                matched_assets = native_owners
        if len(matched_assets) > 1:
            raise AssetKitError(f"Ambiguous target {target!r}; use one of {sorted(matched_assets)}")
        if matched_assets:
            asset = self.registry.get(next(iter(matched_assets)))
            if asset is not None:
                whole_asset = target in {asset.id, asset.owner_dir}
                asset_ids = {asset.id} if whole_asset else set()
                matches = tuple(
                    (asset, rev, exp)
                    for rev in asset.revisions
                    for exp in rev.exports
                    if whole_asset or target in {exp.path, f"{asset.id}@{rev.id}:{exp.id}"}
                )
                asset_paths = {exp.path for _, _, exp in matches}
                reviews = self.curation.reviews_for_exports(matches)
                ultrasound = load_ultrasound_reviews(
                    self.repository, self.registry, exports=matches
                )
                scoped_ids = {review.id for review in reviews}
                export_ids = {(rev.id, exp.id) for _, rev, exp in matches}
                revisions_out: list[ShowRevisionView] = []
                for rev in asset.revisions:
                    exports_out: list[ShowExportView] = []
                    for exp in rev.exports:
                        if (rev.id, exp.id) not in export_ids:
                            continue
                        qual = self.curation.qualification_for(
                            exp.path,
                            exp.sha256,
                            asset_id=asset.id,
                            revision_id=rev.id,
                            export_bytes=exp.bytes,
                            review_ids=scoped_ids,
                        )
                        exports_out.append(
                            ShowExportView(
                                recovery=exp.recovery,
                                id=exp.id,
                                path=exp.path,
                                format=exp.format,
                                role=exp.role,
                                variant=exp.variant,
                                sha256=exp.sha256,
                                bytes=exp.bytes,
                                triangles=exp.triangles,
                                storage_status=exp.storage_status,
                                parts=exp.parts,
                                voxel_grid=exp.voxel_grid,
                                frame=exp.frame,
                                qualification=qual,
                            )
                        )
                    if not whole_asset and not exports_out:
                        continue
                    revisions_out.append(
                        ShowRevisionView(
                            retention_reason=rev.retention_reason,
                            release_version=rev.release_version,
                            id=rev.id,
                            status=rev.status,
                            recipe=rev.recipe,
                            provenance=rev.provenance,
                            capabilities=rev.capabilities,
                            exports=tuple(exports_out),
                            frame=rev.frame,
                        )
                    )

                adoptions = self.curation.adoptions_for(asset_paths, asset_ids)
                tasks_out: list[TaskAdoptionView] = []
                for adop in adoptions:
                    task_qual = self.curation.qualification_for(
                        adop.export_path,
                        adop.sha256,
                        use_id=adop.use_id,
                        asset_id=asset.id,
                        revision_id=adop.revision_id,
                        export_bytes=adop.bytes,
                        review_ids=scoped_ids,
                    )
                    matching_ids = set(task_qual.review_ids)
                    matching_reviews = tuple(r for r in reviews if r.id in matching_ids)
                    tasks_out.append(
                        TaskAdoptionView(
                            use_id=adop.use_id,
                            consumer_id=adop.consumer_id,
                            revision_id=adop.revision_id,
                            export_path=adop.export_path,
                            sha256=adop.sha256,
                            part_ids=adop.part_ids,
                            requirement_ids=adop.requirement_ids,
                            adoption_status=adop.status,
                            qualified=task_qual.qualified,
                            qualification_decisions=task_qual.qualification_decisions,
                            assessments=matching_reviews,
                        )
                    )

                return ShowAssetResult(
                    target=target,
                    asset=AssetHeader(
                        default_revision=asset.default_revision,
                        id=asset.id,
                        title=asset.title,
                        kind=asset.kind,
                        owner_dir=asset.owner_dir,
                        source_manifest=asset.source_manifest,
                        families=asset.families,
                        concepts=asset.concepts,
                        unresolved=asset.unresolved,
                        status=asset.status,
                    ),
                    revisions=tuple(revisions_out),
                    tasks=tuple(tasks_out),
                    reviews=(*reviews, *ultrasound),
                    qualifications=self.curation.qualifications_for(asset_paths, asset_ids),
                    selections=self.curation.selections_for(
                        asset_paths, asset_ids, reviews=reviews
                    ),
                )

        consumer = self.delivery.get(target)
        if consumer is not None:
            return ShowConsumerResult(target=target, consumer=consumer)

        return UnknownTargetResult(target=target)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schemaVersion": 1,
            "repository": str(self.repository),
            "counts": self.counts(),
            "vocab": self.vocab.to_dict(),
            "assets": self.registry.to_dict(),
            "consumers": self.delivery.to_dict(),
            **self.curation.to_dict(),
        }
