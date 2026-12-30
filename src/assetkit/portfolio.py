"""Library facets. Selection, reader purpose and assessment have independent owners."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from med_assets.artifacts import unique_keys
from med_assets.teaching import SELECTIONS
from med_assets.ultrasound.review_archives import REVIEW_CACHE, ReviewArchives

from .blobs import verify
from .evidence import ReviewImage
from .guides import read_guides
from .registry import AssetRegistry
from .ultrasound_reviews import load_ultrasound_reviews

type Row = dict[str, Any]
ANATOMY = "reviews/asset-anatomy.json"


def product(consumer: str) -> str | None:
    """Return only the supported product context, independent of load stage."""
    if consumer.startswith("ultrasound:case:"):
        return "exams"
    return {
        "body-systems": "body",
        "bio-os": "bio-os",
        "gallery": "gallery",
        "guides": "guides",
        "visit": "exams",
        "ultrasound": "replay",
        "workshop": "workshop",
    }.get(consumer.partition(":")[0])


def classify(repo: Path, items: list[Row]) -> None:
    """Extend register anatomy with explicit many-to-many membership by stable ID."""

    def read(rel: str):
        return json.loads((repo / rel).read_bytes(), object_pairs_hook=unique_keys)

    labels = (
        {c["id"]: c["label"] for c in read(SELECTIONS)["collections"]}
        if (repo / SELECTIONS).exists()
        else {}
    )
    labels.update({"cellular": "Cellular structures", "molecular": "Molecular structures"})
    more = read(ANATOMY) if (repo / ANATOMY).exists() else {}
    groups: dict[str, list[str]] = defaultdict(list)
    for group, ids in more.items():
        if group not in labels or not isinstance(ids, list) or len(set(ids)) != len(ids):
            raise ValueError(f"Invalid anatomy group: {group}")
        for key in ids:
            groups[key].append(labels[group])
    for item in items:
        labels_for_item = [
            labels[e["collectionId"]] for e in item["exports"] if e.get("collectionId") in labels
        ]
        item["anatomy"] = list(dict.fromkeys([*labels_for_item, *groups[item["id"]]]))
        item["collection"] = next(iter(item["anatomy"]), "Unclassified")


def guide_coverage(repo: Path) -> list[Row]:
    doc = read_guides(repo)
    if not doc:
        return []
    return [
        dict(
            id=name,
            title=region.title,
            targets={k: v.to_dict() for k, v in region.targets.items()},
            coverage={
                role: dict(matched=sum(m.ref is not None for m in members), total=len(members))
                for role in ("display", "contact", "regional-source", "acquisition")
                if (members := [m for g in region.scopes for m in g.members if m.role == role])
            },
        )
        for name, region in doc.regions.items()
    ]


def package_guides(repo: Path, directory: str, owners: set[str]) -> list[str]:
    """Keep child revision guides distinct from documentation of the entire package."""
    result = []
    for base, dirs, files in (repo / directory).walk():
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".") and (base / d).relative_to(repo).as_posix() not in owners
        ]
        if "README.md" in files and not (base / "README.md").is_symlink():
            result.append((base / "README.md").relative_to(repo).as_posix())
    return sorted(result)


def witness(repo: Path, image: ReviewImage, archives: ReviewArchives) -> Row:
    """Only authorize the original reviewed image or its byte-identical local restore."""
    claim = verify(repo, image.path, image.sha256)
    view: Row = dict(path=image.path, sha256=image.sha256, label=Path(image.path).stem)
    if claim.status == "missing" and (member := archives.members.get(repo / image.path)):
        archives.digest(repo / image.path, image.sha256)
        claim = verify(repo, f"{REVIEW_CACHE}/{image.path}", image.sha256, member[1]["bytes"])
        view["archive"] = member[0]
    view["availability"] = claim.status
    if claim.status == "verified":
        view["preview"] = dict(path=claim.path, sha256=image.sha256, bytes=claim.bytes)
    return view


def mesh_evidence(repo: Path, registry: AssetRegistry) -> dict[str, list[Row]]:
    """Use export keys rather than paths. One path can have multiple readers."""
    result: dict[str, list[Row]] = defaultdict(list)
    archives = ReviewArchives.read(repo)
    previews: dict[ReviewImage, Row] = {}
    for r in load_ultrasound_reviews(repo, registry):
        views = []
        for image in r.images:
            if image not in previews:
                previews[image] = witness(repo, image, archives)
            views.append(previews[image])
        axes = ("fidelity", "form", "readability", "economy")
        result[r.export_ref.key].append(
            dict(
                kind="ultrasound",
                evidenceId=hashlib.sha256(
                    json.dumps(
                        r.model_dump(mode="json", exclude={"binding_status"}), sort_keys=True
                    ).encode()
                ).hexdigest(),
                assessment=f"{r.owner_path}#{r.id}",
                owner=r.owner_path,
                scope=r.scope,
                status=r.binding_status,
                case=r.case,
                chapter=r.chapter,
                part=r.part,
                task=r.task,
                date=r.reviewed_on,
                reviewer=r.reviewer,
                rubric=dict(path=r.rubric, sha256=r.rubric_sha256),
                limits=r.limits,
                scores=[r.scores.get(a) for a in axes],
                observations=[r.score_evidence.get(a) for a in axes],
                views=views,
                selected=False,
                chapterSha256=r.chapter_sha256,
            )
        )
    return result


def source_uses(items: list[Row]) -> None:
    """Index revision dependencies separately from product uses and cost."""
    by_key = {e["key"]: e for a in items for e in a["exports"]}
    for item in items:
        done = set()
        for e in item["exports"]:
            if e["revision"] in done:
                continue
            done.add(e["revision"])
            for ref in e["upstream"]:
                key = f"{ref['asset']}@{ref['revision']}:{ref['export']}"
                if key in by_key:
                    by_key[key].setdefault("dependents", []).append(
                        dict(
                            asset=item["id"],
                            title=item["title"],
                            revision=e["revision"],
                            status=e["status"],
                        )
                    )
