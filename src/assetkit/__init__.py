"""AssetKit: medical teaching asset management library."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from . import blobs, build, curation, delivery, inventory, models, registry, vocab
    from .blobs import BlobRef, MeshStats, inspect_mesh, normalize_path, verify
    from .build import (
        BuildResult,
        BuildRunner,
        BuildSpec,
        SyncDiff,
        SyncExportChange,
        VerifiedOutput,
        apply_record_sync,
        plan_build,
        plan_record_sync,
        run_build,
        sync_manifest,
    )
    from .curation import (
        Adoption,
        CurationStore,
        ExportReview,
        GalleryAssetView,
        GalleryExportView,
        GalleryProjection,
        GalleryRevisionView,
        Qualification,
        QualificationStatus,
        R2SyncItem,
        Review,
        Selection,
    )
    from .delivery import (
        AffectedConsumer,
        BudgetPolicy,
        BundleItem,
        Consumer,
        DeliveryGraph,
        EconomyReport,
        ImpactResult,
        OpenGap,
        Pin,
        Recommendation,
        Requirement,
        RequirementResolution,
        ResolveCandidate,
        ResolveResult,
        RuntimeBundle,
        UseCaseMetrics,
    )
    from .errors import AssetKitError
    from .inventory import (
        AssetFootprint,
        ExactDuplicateGroup,
        InventoryExportEntry,
        InventoryReport,
        InventorySummary,
        NearDuplicateCluster,
        build_inventory,
        format_inventory_report,
    )
    from .models import AssetModel
    from .records import PortCheck, PortExpectation, check_port
    from .recovery import RecoveryLocator
    from .registry import (
        Asset,
        AssetRegistry,
        BytePin,
        CoordinateFrame,
        Export,
        ExportRef,
        Part,
        Provenance,
        RecordExportRef,
        ResolvedExport,
        Revision,
        SpatialFrame,
    )
    from .ultrasound_reviews import UltrasoundReview
    from .vocab import Concept, ConceptEdge, ConceptGraph
    from .workspace import (
        AssetHeader,
        AssetSummary,
        ConsumerSummary,
        FindResult,
        PartSummary,
        ShowAssetResult,
        ShowConsumerResult,
        ShowExportView,
        ShowResult,
        ShowReviewResult,
        ShowRevisionView,
        TaskAdoptionView,
        UnknownTargetResult,
        Workspace,
    )

__all__ = [
    "Adoption",
    "AffectedConsumer",
    "Asset",
    "AssetFootprint",
    "AssetHeader",
    "AssetKitError",
    "AssetModel",
    "AssetRegistry",
    "AssetSummary",
    "BlobRef",
    "BudgetPolicy",
    "BuildResult",
    "BuildRunner",
    "BuildSpec",
    "BundleItem",
    "BytePin",
    "Concept",
    "ConceptEdge",
    "ConceptGraph",
    "Consumer",
    "ConsumerSummary",
    "CoordinateFrame",
    "CurationStore",
    "DeliveryGraph",
    "EconomyReport",
    "ExactDuplicateGroup",
    "Export",
    "ExportRef",
    "ExportReview",
    "FindResult",
    "GalleryAssetView",
    "GalleryExportView",
    "GalleryProjection",
    "GalleryRevisionView",
    "ImpactResult",
    "InventoryExportEntry",
    "InventoryReport",
    "InventorySummary",
    "MeshStats",
    "NearDuplicateCluster",
    "OpenGap",
    "Part",
    "PartSummary",
    "Pin",
    "PortCheck",
    "PortExpectation",
    "Provenance",
    "Qualification",
    "QualificationStatus",
    "R2SyncItem",
    "Recommendation",
    "RecordExportRef",
    "RecoveryLocator",
    "Requirement",
    "RequirementResolution",
    "ResolveCandidate",
    "ResolveResult",
    "ResolvedExport",
    "Review",
    "Revision",
    "RuntimeBundle",
    "Selection",
    "ShowAssetResult",
    "ShowConsumerResult",
    "ShowExportView",
    "ShowResult",
    "ShowReviewResult",
    "ShowRevisionView",
    "SpatialFrame",
    "SyncDiff",
    "SyncExportChange",
    "TaskAdoptionView",
    "UltrasoundReview",
    "UnknownTargetResult",
    "UseCaseMetrics",
    "VerifiedOutput",
    "Workspace",
    "apply_record_sync",
    "blobs",
    "build",
    "build_inventory",
    "check_port",
    "curation",
    "delivery",
    "format_inventory_report",
    "inspect_mesh",
    "inventory",
    "models",
    "normalize_path",
    "plan_build",
    "plan_record_sync",
    "registry",
    "run_build",
    "sync_manifest",
    "verify",
    "vocab",
]

_MODULE_EXPORTS = {
    "blobs": "BlobRef MeshStats inspect_mesh normalize_path verify",
    "build": (
        "BuildResult BuildRunner BuildSpec SyncDiff SyncExportChange "
        "VerifiedOutput apply_record_sync plan_build plan_record_sync run_build "
        "sync_manifest"
    ),
    "curation": (
        "Adoption CurationStore ExportReview GalleryAssetView GalleryExportView "
        "GalleryProjection GalleryRevisionView Qualification QualificationStatus "
        "R2SyncItem Review Selection"
    ),
    "delivery": (
        "AffectedConsumer BudgetPolicy BundleItem Consumer DeliveryGraph "
        "EconomyReport ImpactResult OpenGap Pin Recommendation Requirement "
        "RequirementResolution ResolveCandidate ResolveResult RuntimeBundle "
        "UseCaseMetrics"
    ),
    "errors": "AssetKitError",
    "inventory": (
        "AssetFootprint ExactDuplicateGroup InventoryExportEntry InventoryReport "
        "InventorySummary NearDuplicateCluster build_inventory "
        "format_inventory_report"
    ),
    "models": "AssetModel",
    "records": "PortCheck PortExpectation check_port",
    "registry": (
        "Asset AssetRegistry CoordinateFrame Export ExportRef Part Provenance "
        "RecordExportRef Revision SpatialFrame BytePin ResolvedExport"
    ),
    "ultrasound_reviews": "UltrasoundReview",
    "vocab": "Concept ConceptEdge ConceptGraph",
    "workspace": (
        "AssetHeader AssetSummary ConsumerSummary FindResult PartSummary "
        "ShowAssetResult ShowConsumerResult ShowExportView ShowResult "
        "ShowReviewResult ShowRevisionView TaskAdoptionView UnknownTargetResult "
        "Workspace"
    ),
    "recovery": "RecoveryLocator",
}
_EXPORT_MODULE = {
    name: module for module, names in _MODULE_EXPORTS.items() for name in names.split()
}


def __getattr__(name: str) -> object:
    if name in _EXPORT_MODULE:
        value = getattr(import_module(f".{_EXPORT_MODULE[name]}", __name__), name)
    elif name in __all__:
        value = import_module(f".{name}", __name__)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
