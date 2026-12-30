"""Read-only library shared by command line and loopback clients."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NotRequired, TypedDict

from med_assets.artifacts import unique_keys
from med_assets.delivery_catalog import DELIVERY_CACHE, DELIVERY_INDEX
from med_assets.derivatives import AssessmentIdentities
from med_assets.teaching import target_result

from .blobs import safe_path, verify
from .lifecycle import apply_audit
from .portfolio import classify, guide_coverage, mesh_evidence, package_guides, product, source_uses
from .recovery import GalleryRecovery
from .similarity import add_plan
from .workspace import Workspace


class Finding(TypedDict):
    kind: str
    severity: str
    message: str
    evidence: str
    key: NotRequired[str]


@dataclass(frozen=True)
class Media:
    path: str
    digest: str
    size: int
    format: str


type Row = dict[str, Any]
type Rule = Callable[[Row], Iterable[Finding]]
type Contributor = Callable[[Path], Iterable[Row]]


def read(path: Path) -> Row:
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def identity_issues(item: Row) -> Iterable[Finding]:
    for e in item["exports"]:
        if e["storage"] not in {"verified", "hydrated"}:
            recoverable = bool(e.get("recovery")) and e["storage"] in {"missing", "pointer-match"}
            yield Finding(
                kind="Storage",
                severity="Check" if recoverable else "Issue",
                message=f"{e['revision']} · {e['storage']}"
                + (" locally, recovery declared" if recoverable else ""),
                evidence=e["path"],
                key=e["key"],
            )


def maintenance(item: Row) -> Iterable[Finding]:
    if item["kind"] in {"diagram", "lesson"}:
        return
    if not item["guides"] and item["status"] == "maintained":
        yield Finding(
            kind="Documentation",
            severity="Note",
            message="No package or revision guide",
            evidence=item["owner"],
        )
    stale = {e["revision"] for e in item["exports"] if e.get("changedReview")}
    for e in item["exports"]:
        if e.get("changedReview"):
            yield Finding(
                kind="Lifecycle",
                severity="Check",
                message="Recheck the draft after an input or evidence change",
                evidence=e["changedReview"],
                key=e["key"],
            )
        if e["status"] == "maintained" and not (
            e["uses"] or e["selected"] or e.get("dependents") or e.get("archive")
        ):
            yield Finding(
                kind="Usage",
                severity="Check",
                message="No indexed reader for this export. Check external uses.",
                evidence=item["owner"],
                key=e["key"],
            )
        if (
            e["status"] == "draft"
            and e["revision"] not in stale
            and not e.get("draftReview")
            and any(
                u["product"] == "guides" and u["stage"] in {"regional-source", "contact", "display"}
                for u in e["uses"]
            )
        ):
            yield Finding(
                kind="Lifecycle",
                severity="Check",
                message="Draft used by the selected Guides study",
                evidence=item["owner"],
                key=e["key"],
            )
        for r in e["reviews"]:
            if r["selected"] and (r["outcome"] == "Open" or r["status"] == "blocked"):
                yield Finding(
                    kind="Assessment",
                    severity="Check",
                    message=r["task"],
                    evidence=r["owner"],
                    key=e["key"],
                )


def related_media(repo: Path) -> Iterable[Row]:
    # These owners retain their own terminology and identifiers.
    for folder in sorted((repo / "diagrams").glob("*/exports")):
        if folder.is_symlink():
            continue
        paths = [
            p.relative_to(repo).as_posix() for p in sorted(folder.glob("*/*.svg"), reverse=True)
        ]
        if paths:
            yield dict(
                id="diagram:" + folder.parent.name,
                title=folder.parent.name.replace("_", " ").title(),
                kind="diagram",
                owner=folder.parent.relative_to(repo).as_posix() + "/README.md",
                paths=paths,
                sources=[
                    p.relative_to(repo).as_posix()
                    for p in sorted((folder.parent / "recipes").glob("*/*.svg"))
                    if not p.is_symlink()
                ],
            )
    index = repo / "lessons/body-systems/display/index.json"
    if index.is_file():
        for system in json.loads(index.read_bytes()):
            yield dict(
                id="lesson:" + system["id"],
                title=system["name"],
                kind="lesson",
                owner="lessons/body-systems/README.md",
                description=system["function"],
                paths=[f["path"] for plate in system["plates"] for f in plate["frames"]],
            )


def media_item(repo: Path, item: Row) -> Row:
    rows = []
    for path in item.pop("paths"):
        if not path.startswith(("diagrams/", "lessons/body-systems/display/")):
            raise ValueError("Invalid collection media path")
        ext = Path(path).suffix[1:]
        if ext not in {"svg", "webp", "png"}:
            raise ValueError("Unsupported collection media")
        claim = verify(repo, path)
        rows.append(
            dict(
                key=item["id"] + "/" + path,
                revision=Path(path).parent.name,
                id=Path(path).stem,
                path=path,
                format=ext,
                storage=claim.status,
                sha256=claim.sha256,
                bytes=claim.bytes,
                uses=[],
                reviews=[],
                parts=[],
            )
        )
    return dict(
        **item,
        guide=item["owner"],
        status=None,
        exports=rows,
    )


def review_preview(repo: Path, claim: Row, identities: AssessmentIdentities) -> Row | None:
    """Find a local review image without changing the assessed source identity."""
    path = claim.get("checkoutPath", claim["path"])
    digest, size = claim.get("sha256"), claim.get("bytes")
    if not digest or not size:
        return None
    original = verify(repo, path, digest, size)
    if original.status == "verified":
        return claim
    display = identities.retained_sources.get(path)
    if not display or original.status != "missing":
        return None
    source, output = display["source"], display["output"]
    if (source["sha256"], source["bytes"]) != (digest, size):
        return None
    cached = f"{DELIVERY_CACHE}/{digest}"
    found = verify(repo, cached, digest, size)
    if found.status == "verified":
        return dict(claim, checkoutPath=cached)
    if (
        found.status == "missing"
        and verify(repo, output["path"], output["sha256"], output["bytes"]).status == "verified"
    ):
        return dict(output)
    return None


def inspection_views(repo: Path, owner: str, asset: Row) -> dict[tuple[str, str], Row]:
    """Bind rendered inspection pairs without granting a teaching assessment."""
    views: dict[tuple[str, str], Row] = {}
    declared = set()
    for entry in asset.get("artifacts", []):
        if entry.get("role") != "inspection":
            continue
        key = entry["revisionId"], entry["exportId"]
        source = next(
            (
                e
                for rev in asset["revisions"]
                if rev["revisionId"] == key[0]
                for e in rev["exports"]
                if e["id"] == key[1]
            ),
            None,
        )
        if source is None or source["sha256"] != entry["exportSha256"] or key in declared:
            raise ValueError(f"Stale or ambiguous inspection for {asset['assetId']} {key}")
        declared.add(key)
        local = safe_path(repo / owner, entry["path"])
        if local.suffix != ".webp":
            raise ValueError(f"Expected a WebP inspection in {owner}")
        path = local.relative_to(repo).as_posix()
        checked = verify(repo, path, entry["sha256"], entry["bytes"])
        if checked.status == "verified":
            views[key] = dict(entry, path=path)
    return views


def catalog(ws: Workspace) -> list[Row]:
    repo = ws.repository
    choices = {s.export_path: s for s in ws.curation.selections}
    uses: dict[str, list[Row]] = defaultdict(list)
    for c in ws.delivery.consumers:
        for p in c.pins:
            uses[f"{p.asset_id}@{p.revision_id}:{p.export_id}"].append(
                dict(
                    stage=p.stage or "runtime",
                    id=c.id,
                    title=c.title,
                    owner=c.owner_path,
                    product=product(c.id),
                    contexts=p.contexts,
                    presets=p.presets,
                )
            )
    reviews: dict[str, list[Row]] = defaultdict(list)
    mesh_reviews = mesh_evidence(repo, ws.registry)
    identities = AssessmentIdentities(repo)
    for review in ws.curation.reviews:
        choice = choices.get(review.export_path)
        reviews[review.export_path].append(
            dict(
                kind="teaching",
                status=review.status,
                rubric=review.rubric,
                outcome=target_result(list(review.scores.values()), review.target),
                exemptions=(review.target or {}).get("exemptions", {}),
                observations=[ax.get("observation") for ax in review.axes or ()],
                task=review.task,
                assessment=review.id,
                owner=review.owner_path,
                scores=list(review.scores.values()),
                selected=bool(choice and choice.review_id == review.id),
                reviewer=review.reviewer,
                date=review.assessed_at,
                views=[
                    dict(view, preview=review_preview(repo, view, identities))
                    for view in (review.evidence.views if review.evidence else [])
                ],
            )
        )
    delivery = repo / DELIVERY_INDEX
    public = {row.get("sha256") for row in read(delivery)["assets"]} if delivery.exists() else set()
    items = []
    owners = {a.owner_dir for a in ws.registry.assets}
    guides = {d: package_guides(repo, d, owners) for d in owners}
    for a in ws.registry.assets:
        guide = a.owner_dir + "/README.md"
        record = read(repo / str(a.source_manifest))
        raw = next(entry for entry in record["assets"] if entry["assetId"] == a.id)
        sources = {s["sourceId"]: s for s in raw.get("sources", [])}
        inspections = inspection_views(repo, a.owner_dir, raw)
        rows = []
        for rev in a.revisions:
            raw_rev = next(v for v in raw["revisions"] if v["revisionId"] == rev.id)
            upstream = [ref.to_dict() for ref in rev.upstream]
            for e in rev.exports:
                key = f"{a.id}@{rev.id}:{e.id}"
                choice = choices.get(e.path)
                frame = e.frame or rev.frame
                rows.append(
                    dict(
                        key=key,
                        id=e.id,
                        revision=rev.id,
                        status=rev.status,
                        reason=rev.retention_reason,
                        version=rev.release_version,
                        path=e.path,
                        sha256=e.sha256,
                        bytes=e.bytes,
                        format=e.format,
                        role=e.role,
                        triangles=e.triangles,
                        storage=e.storage_status,
                        archive=ws.replay.get((e.sha256 or "", e.bytes or 0), ()),
                        recovery=e.recovery.to_dict() if e.recovery else None,
                        listed=e.sha256 in public,
                        parts=[dict(label=p.label, selectors=p.selectors) for p in e.parts],
                        frame=frame.to_dict() if frame else None,
                        affine=e.voxel_grid.ras_mm_from_voxel if e.voxel_grid else None,
                        provenance=rev.provenance.to_dict(),
                        recipe=rev.recipe,
                        inspection=inspections.get((rev.id, e.id)),
                        uses=uses[key],
                        selected=e.path in choices,
                        registerId=choice.family_id if choice else None,
                        collectionId=choice.collection_id if choice else None,
                        reviews=reviews[e.path] + mesh_reviews[key],
                        upstream=upstream,
                        sources=sorted(
                            {
                                sources[s]["sha256"]
                                for s in raw_rev.get("sourceIds", [])
                                if s in sources and sources[s].get("sha256")
                            }
                        ),
                    )
                )
                if e.storage_status == "missing" and isinstance(e.recovery, GalleryRecovery):
                    # The package binds this public route. Never shadow a local file,
                    # including an LFS pointer or a damaged checkout, with cached bytes.
                    cached = f"{DELIVERY_CACHE}/{e.sha256}"
                    copy = verify(repo, cached, e.sha256, e.bytes)
                    if copy.status != "missing":
                        rows[-1].update(storage=copy.status, checkoutPath=cached)
        rows.sort(
            key=lambda r: (
                r["revision"] != a.default_revision,
                not r["selected"],
                r["format"] != "glb",
                r["storage"] != "verified",
            )
        )
        items.append(
            dict(
                id=a.id,
                owner=a.source_manifest,
                guide=guide if (repo / guide).is_file() else None,
                title=a.title,
                kind=a.kind,
                status=a.status,
                default=a.default_revision,
                guides=guides[a.owner_dir],
                exports=rows,
            )
        )
    source_uses(items)
    return items


def inspect_library(
    repo: Path,
    *,
    rules: tuple[Rule, ...] = (identity_issues, maintenance),
    contributors: tuple[Contributor, ...] = (related_media,),
) -> Row:
    ws = Workspace.load(repo)
    items = catalog(ws)
    for contribute in contributors:
        items.extend(media_item(repo, item) for item in contribute(repo))
    classify(repo, items)
    promotion = apply_audit(repo, items)
    for item in items:
        item["findings"] = [f for rule in rules for f in rule(item)]
    covered = {
        p
        for item in items
        if item["kind"] == "diagram"
        for p in [*item.get("sources", []), *(e["path"] for e in item["exports"])]
    }
    return dict(
        items=items,
        unregistered=[r for r in ws.undeclared_files() if r["path"] not in covered],
        counts=ws.registry.counts(),
        regions=guide_coverage(repo),
        promotion=promotion,
    )


def dashboard(repo: Path, *, presentations: bool = False) -> Row:
    """Join the read-only inventory with saved source decisions for CLI and browser."""
    root = repo.resolve()
    result = inspect_library(root)
    add_plan(root, result, presentations=presentations)
    return result
