"""Evidence values shared by projections and their readers."""

from typing import Literal

from pydantic import Field

from .entities import RecordExportRef
from .models import AssetModel


class ReviewImage(AssetModel):
    path: str
    sha256: str


class UltrasoundReview(AssetModel):
    """A reviewed learner task on a packed mesh or a worked-case recipe."""

    id: str
    kind: Literal["mesh", "recipe"]
    binding_status: Literal["recorded", "verified"]
    owner_path: str
    binding_owner: str
    case: str
    chapter: str | None = None
    part: str
    task: str
    reviewer: str
    reviewed_on: str
    reviewed_revision: str
    rubric: str
    rubric_sha256: str
    scores: dict[str, int | None] = Field(default_factory=dict)
    score_evidence: dict[str, str] = Field(default_factory=dict)
    score_total: int | None = None
    score_maximum: int | None = None
    scope: str
    limits: tuple[str, ...]
    images: tuple[ReviewImage, ...]
    export_ref: RecordExportRef | None = None
    export_path: str | None = None
    mesh_sha256: str | None = None
    chapter_sha256: str | None = None
    recipe_sha256: str | None = None


class SweepLoadProjection(AssetModel):
    """Economy projection against a prior packed runtime load."""

    hard_loads: int
    projected_mesh_bytes: int
    baseline_mesh_bytes: int
    baseline_manifest_sha256: str
