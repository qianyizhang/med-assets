"""Deterministic JSON CLI over AssetKit bounded contexts (powered by Typer)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

import typer

from med_assets.teaching_cli import (
    REVIEW_ERRORS,
    REVIEW_FAILURE,
    check_teaching,
    promote_teaching,
    recover_teaching,
    render_teaching,
)
from med_assets.teaching_promotion import Promotion

from . import AssetModel, Workspace
from .build import BuildResult, plan_build, run_build, sync_manifest
from .errors import AssetKitError
from .inventory import format_inventory_report
from .records import PortExpectation, check_port
from .recovery import check_asset_recoveries
from .registry import ExportRef
from .ultrasound_reviews import LIVER_REVIEW_ID

app = typer.Typer(
    name="assetkit",
    help="Inspect and maintain teaching assets.",
    no_args_is_help=True,
    add_completion=False,
)
review_app = typer.Typer(
    help="Manage the maintained teaching register and its accepted assessments."
)
app.add_typer(review_app, name="review")


@dataclass
class _State:
    repo: Path
    inspect_glb: bool

    def load(self, *, review_target: str | None = None) -> Workspace:
        return Workspace.load(
            self.repo,
            inspect_glbs=self.inspect_glb,
            review_target=review_target,
        )


def _emit(payload: Any) -> None:
    if isinstance(payload, AssetModel):
        typer.echo(payload.to_json(indent=2))
        return
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


def _state(ctx: typer.Context) -> _State:
    return ctx.obj


def _run(fn) -> None:
    try:
        result = fn()
        _emit(result)
        if isinstance(result, BuildResult) and result.status == "failed":
            raise typer.Exit(code=1)
    except (AssetKitError, OSError, ValueError, KeyError, TypeError) as exc:
        typer.echo(f"assetkit: {exc}", err=True)
        raise typer.Exit(code=2) from exc


@app.callback()
def configure(
    ctx: typer.Context,
    repo: Annotated[Path, typer.Option("--repo", help="Repository root path")] = Path("."),
    inspect_glb: Annotated[
        bool, typer.Option("--inspect-glb", help="Inspect hydrated GLB headers for mesh stats")
    ] = False,
) -> None:
    """Configure shared workspace options."""
    ctx.obj = _State(repo=repo, inspect_glb=inspect_glb)


def _run_review(fn: Callable[[], str]) -> None:
    try:
        typer.echo(fn(), nl=False)
    except REVIEW_ERRORS as error:
        typer.echo(f"{REVIEW_FAILURE}: {error}", err=True)
        raise typer.Exit(code=1) from error


@review_app.callback(invoke_without_command=True)
def review(ctx: typer.Context) -> None:
    """Render the maintained teaching register when no command is given."""
    if ctx.invoked_subcommand is None:
        _run_review(lambda: render_teaching(_state(ctx).repo))


@review_app.command("check")
def review_check(ctx: typer.Context) -> None:
    """Validate accepted teaching tasks and compare the tracked register and scorecard."""

    def check() -> str:
        repo = _state(ctx).repo
        check_asset_recoveries(repo)
        return check_teaching(repo)

    _run_review(check)


@review_app.command("promote")
def review_promote(
    ctx: typer.Context,
    review: Annotated[str, typer.Option("--review", help="Owner assessment path under reviews/")],
    export: Annotated[str, typer.Option("--export", help="Exact package export path")],
    task_id: Annotated[str, typer.Option("--task-id", help="Stable learner task ID")],
    collection_id: Annotated[str, typer.Option("--collection-id", help="Register collection ID")],
    family_id: Annotated[str, typer.Option("--family-id", help="Register family ID")],
    disposition: Annotated[Literal["maintained", "alternative"], typer.Option("--disposition")],
    reviewed_sha256: Annotated[
        str | None,
        typer.Option(
            "--reviewed-sha256", help="Exact reviewed row pin when selection is ambiguous"
        ),
    ] = None,
    replaces: Annotated[
        str | None,
        typer.Option(
            "--replaces", help="Exact maintained export replaced within this collection and family"
        ),
    ] = None,
    new_family_label: Annotated[
        str | None, typer.Option("--new-family-label", help="Label for a new register entry")
    ] = None,
    apply: Annotated[
        bool, typer.Option("--apply", help="Apply the plan locally after a dry run")
    ] = False,
    expect_state: Annotated[
        str | None, typer.Option("--expect-state", help="planSha256 from the reviewed dry run")
    ] = None,
) -> None:
    """Plan or apply a promotion from a pinned reviewed assessment."""
    instruction = Promotion(
        review=review,
        reviewed_sha256=reviewed_sha256,
        export=export,
        task_id=task_id,
        collection_id=collection_id,
        family_id=family_id,
        disposition=disposition,
        replaces=replaces,
        new_family_label=new_family_label,
    )
    _run_review(
        lambda: promote_teaching(
            _state(ctx).repo, instruction, apply=apply, expect_state=expect_state
        )
    )


@review_app.command("recover")
def review_recover(ctx: typer.Context) -> None:
    """Complete an interrupted local teaching promotion."""
    _run_review(lambda: recover_teaching(_state(ctx).repo))


@app.command()
def scan(ctx: typer.Context) -> None:
    """Emit the full workspace projection as JSON."""
    _run(lambda: _state(ctx).load().to_dict())


@app.command()
def validate(
    ctx: typer.Context,
    strict: Annotated[
        bool,
        typer.Option("--strict", help="Require exact package exports and resolved consumer pins"),
    ] = False,
) -> None:
    """Validate invariants across all bounded contexts."""

    def _op() -> dict[str, Any]:
        if strict:
            ws, warnings = Workspace.check_contracts(_state(ctx).repo)
        else:
            ws = _state(ctx).load()
            warnings = ws.validate()
        return {"status": "ok", "counts": ws.counts(), "warnings": warnings}

    _run(_op)


@app.command()
def find(
    ctx: typer.Context,
    query: Annotated[str, typer.Argument(help="Search query across assets, parts, and consumers")],
) -> None:
    """Discover assets, parts, and consumers matching a query."""
    _run(lambda: _state(ctx).load().find(query))


@app.command()
def show(
    ctx: typer.Context,
    target: Annotated[
        str,
        typer.Argument(
            help=(
                "Asset ID, exact export key or path, consumer ID, "
                f"or a supported review ID ({LIVER_REVIEW_ID})"
            )
        ),
    ],
) -> None:
    """Inspect an asset, an exact export, a consumer, or a supported review."""
    _run(lambda: _state(ctx).load(review_target=target).show(target))


@app.command()
def economy(ctx: typer.Context) -> None:
    """Compute reuse, load counts, part/byte utilization, and budget advice."""
    _run(lambda: _state(ctx).load().economy())


@app.command()
def inventory(
    ctx: typer.Context,
    filter_query: Annotated[
        str | None,
        typer.Option(
            "--filter",
            "-f",
            help="Case-insensitive substring filter across asset, dir, part, concept, frame, or donor",
        ),
    ] = None,
    lifecycle: Annotated[
        str | None,
        typer.Option(
            "--lifecycle", help="Select a revision state (maintained, retained, draft, retired)"
        ),
    ] = None,
    dupes: Annotated[
        bool,
        typer.Option("--dupes", help="Show only exact hash duplicates and name-based candidates"),
    ] = False,
    cross_asset: Annotated[
        bool,
        typer.Option(
            "--cross-asset",
            help="Restrict name-based candidates to structures spanning multiple assets",
        ),
    ] = False,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Maximum rows per section (0 for unlimited)"),
    ] = 15,
    min_bytes: Annotated[
        int,
        typer.Option("--min-bytes", help="Minimum declared bytes for a candidate group to appear"),
    ] = 0,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="List individual exports inside each candidate group"),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit the full InventoryReport as structured JSON"),
    ] = False,
) -> None:
    """Display inventory footprints, exact hash duplicates, and name-based mesh candidates."""

    try:
        report = (
            _state(ctx)
            .load()
            .inventory(
                query=filter_query,
                lifecycle=lifecycle,
                min_cluster_bytes=min_bytes,
                cross_asset_only=cross_asset,
            )
        )
        if as_json:
            _emit(report)
            return
        typer.echo(
            format_inventory_report(report, limit=limit, dupes_only=dupes, verbose=verbose),
            nl=False,
        )
    except (AssetKitError, OSError, ValueError, KeyError, TypeError) as exc:
        typer.echo(f"assetkit: {exc}", err=True)
        raise typer.Exit(code=2) from exc


@app.command()
def impact(
    ctx: typer.Context,
    target: Annotated[str, typer.Argument(help="Asset ID, export key, or repo-relative path")],
) -> None:
    """Trace consumers, reviews, and selections affected by a target."""
    _run(lambda: _state(ctx).load(review_target=target).impact(target))


@app.command()
def resolve(
    ctx: typer.Context,
    consumer_id: Annotated[str, typer.Argument(help="Consumer ID")],
    req: Annotated[str | None, typer.Option("--req", help="Specific requirement ID")] = None,
) -> None:
    """Resolve candidate assets/parts for a consumer's requirements."""
    _run(lambda: _state(ctx).load().resolve(consumer_id, req))


@app.command()
def bundle(
    ctx: typer.Context,
    consumer_id: Annotated[str, typer.Argument(help="Consumer ID")],
) -> None:
    """Plan a consumer load and report the storage status of each export."""
    _run(lambda: _state(ctx).load().bundle(consumer_id))


@app.command()
def gaps(
    ctx: typer.Context,
    prefix: Annotated[str | None, typer.Option("--prefix", help="Consumer ID prefix")] = None,
) -> None:
    """List open-gap and rebuild-required consumer requirements."""

    def _op() -> dict[str, Any]:
        ws = _state(ctx).load()
        return {"openGaps": [g.to_dict() for g in ws.delivery.open_gaps(prefix)]}

    _run(_op)


@app.command()
def build(
    ctx: typer.Context,
    asset_id: Annotated[str, typer.Argument(help="Asset ID")],
    revision_id: Annotated[str, typer.Argument(help="Revision ID")],
    apply: Annotated[
        bool, typer.Option("--apply", help="Execute recipe (dry-run default)")
    ] = False,
) -> None:
    """Plan or execute an Asset Revision recipe."""

    def _op() -> Any:
        ws = _state(ctx).load()
        spec = plan_build(ws.repository, ws.registry, asset_id, revision_id)
        return run_build(ws.repository, spec, apply=apply)

    _run(_op)


@app.command()
def sync(
    ctx: typer.Context,
    manifest: Annotated[str, typer.Argument(help="Repo-relative path to asset.record.json")],
    apply: Annotated[
        bool, typer.Option("--apply", help="Write the planned record changes")
    ] = False,
    expect_plan: Annotated[
        str | None, typer.Option("--expect-plan", help="Require the token from a reviewed dry run")
    ] = None,
) -> None:
    """Plan or apply package record synchronization."""

    _run(lambda: sync_manifest(_state(ctx).repo, manifest, apply=apply, expect_plan=expect_plan))


@app.command("check-port")
def check_port_command(
    ctx: typer.Context,
    target: Annotated[str, typer.Argument(help="Exact asset@revision:export key")],
    record: Annotated[str, typer.Option("--record", help="Expected canonical owner record")],
    path: Annotated[str, typer.Option("--path", help="Independently pinned payload path")],
    sha256: Annotated[str, typer.Option("--sha256", help="Independently pinned SHA-256")],
    size: Annotated[int, typer.Option("--bytes", help="Independently pinned byte count")],
    triangles: Annotated[
        int | None, typer.Option("--triangles", help="Independently expected triangle count")
    ] = None,
    selector: Annotated[
        list[str] | None, typer.Option("--selector", help="Required selector (repeatable)")
    ] = None,
    allow_lfs_pointer: Annotated[
        bool, typer.Option("--allow-lfs-pointer", help="Permit offline identity-only verification")
    ] = False,
    closed_slicer: Annotated[
        bool,
        typer.Option("--closed-slicer", help="Check closed topology on a hydrated packed mesh"),
    ] = False,
) -> None:
    """Require native ownership, exact registered identity, and a verified payload."""

    def _op() -> Any:
        asset, at, revision_export = target.partition("@")
        revision, colon, export = revision_export.partition(":")
        if not (asset and at and revision and colon and export):
            raise AssetKitError(f"Expected an exact asset@revision:export key: {target}")
        expected = PortExpectation(
            ref=ExportRef(asset=asset, revision=revision, export=export),
            record=record,
            path=path,
            sha256=sha256,
            bytes=size,
            triangles=triangles,
            selectors=tuple(selector or ()),
        )
        return check_port(
            _state(ctx).repo,
            expected,
            allow_lfs_pointer=allow_lfs_pointer,
            closed_slicer=closed_slicer,
        )

    _run(_op)


@app.command("compile")
def compile_target(
    ctx: typer.Context,
    target: Annotated[
        Literal["gallery", "r2"], typer.Option("--target", help="Projection target")
    ] = "gallery",
) -> None:
    """Compile downstream projections (gallery index or r2 sync plan)."""

    def _op() -> Any:
        ws = _state(ctx).load()
        if target == "gallery":
            return ws.compile_gallery()
        return {"items": [item.to_dict() for item in ws.plan_r2_sync()]}

    _run(_op)


@app.command()
def library(ctx: typer.Context) -> None:
    """Export the complete dashboard inventory, usage and findings as JSON."""
    from .library import dashboard

    _run(lambda: dashboard(_state(ctx).repo))


@app.command()
def audit(ctx: typer.Context) -> None:
    """Identify unregistered material and maintenance issues without modifying it."""
    from .library import dashboard

    def report():
        result = dashboard(_state(ctx).repo)
        return {
            "unregistered": result["unregistered"],
            "promotion": result["promotion"],
            "plan": result["plan"],
            "findings": {
                item["id"]: item["findings"] for item in result["items"] if item["findings"]
            },
        }

    _run(report)


@app.command()
def serve(ctx: typer.Context, port: Annotated[int, typer.Option(min=0, max=65535)] = 8891) -> None:
    """Serve the local library and similarity review ledger on IPv4 loopback."""
    from .server import serve as start

    start(_state(ctx).repo, port)


@app.command()
def reuse(
    ctx: typer.Context,
    candidate: Annotated[
        str,
        typer.Argument(help="Repository-relative GLB or packed mesh, including scratch outputs"),
    ],
    base: Annotated[
        str | None,
        typer.Option(help="Always include this exact export key, even after substantial edits"),
    ] = None,
) -> None:
    """Find existing owners and affected uses before registering or polishing a mesh."""
    from .library import inspect_library
    from .reuse import check_reuse

    repo = _state(ctx).repo.resolve()
    _run(lambda: check_reuse(repo, inspect_library(repo), candidate, base=base))


@app.command()
def similar(
    ctx: typer.Context,
    left: Annotated[str | None, typer.Argument()] = None,
    right: Annotated[str | None, typer.Argument()] = None,
    maintenance: Annotated[
        bool,
        typer.Option(
            "--maintenance",
            help="Audit registered maintenance pairs and fail on unresolved commitments.",
        ),
    ] = False,
    verify: Annotated[
        bool,
        typer.Option("--verify", help="Check triangle correspondence for all shortlisted pairs."),
    ] = False,
) -> None:
    """Screen the library or compare two exact export keys."""
    from .library import inspect_library
    from .similarity import detail, entries, queue

    def report():
        repo = _state(ctx).repo.resolve()
        if bool(left) != bool(right):
            raise ValueError("Provide both export keys or neither")
        if maintenance and (left or right):
            raise ValueError("Use --maintenance without export keys")
        index = entries(repo, inspect_library(repo), screen=not maintenance)
        if maintenance:
            result = queue(repo, index, maintenance=True, verify=verify)
            if not result["pairs"] or result["unresolved"]:
                _emit(result)
                raise typer.Exit(code=1)
            return result
        return (
            detail(repo, index, left, right)
            if left and right
            else queue(repo, index, verify=verify)
        )

    _run(report)


@app.command()
def curate(ctx: typer.Context, submission: Path) -> None:
    """Save one reviewed pair from JSON with the current comparison token."""
    from .library import inspect_library, read
    from .similarity import Submission, entries, save

    def apply():
        repo = _state(ctx).repo.resolve()
        decision = Submission.model_validate(read(submission))
        return save(repo, entries(repo, inspect_library(repo), screen=False), decision)

    _run(apply)


def main() -> None:
    app()
