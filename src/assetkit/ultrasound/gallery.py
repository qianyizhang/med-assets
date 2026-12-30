"""Resolve the ultrasound Library from admitted native exports and reviewed tasks."""

import json
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote

from med_assets.artifacts import repo_file, unique_keys
from med_assets.ultrasound import RUBRIC_PATH, validate_reviews
from med_assets.ultrasound.review_archives import REVIEW_ROOT, ReviewArchives

from ..gallery import read_library_admission
from ..package_records import record_assets
from ..registry import AssetRegistry, ExportRef

SELECTION = "reviews/ultrasound/library.json"
EARLY_TORSO = "anatomy:authored:pregnancy-early@r02:torso"


def reviewed_uses(archives, binding, key, ref, package):
    scores = {(r["case"], r["chapter"], r["revision"]): r for r in package["records"]}
    if len(scores) != len(package["records"]):
        raise ValueError(f"Duplicate Library assessment: {key}")
    uses = []
    for task in binding["uses"]:
        use = {k: task[k] for k in ("case", "chapter", "title", "visit", "group", "label")}
        review = scores.pop((task["case"], task["chapter"], ref.key), None)
        if (
            not review
            or review["part"] != task["part"]
            or review["meshSha256"] != binding["sha256"]
            or review["chapterSha256"] != task["chapterSha256"]
        ):
            raise ValueError(
                f"Stale worked Library assessment: {key} in {task['case']}/{task['chapter']}"
            )
        use["review"] = {
            k: review[k]
            for k in ("reviewer", "reviewedOn", "task", "note", "scores", "scoreEvidence")
        }
        comparison = review["comparison"]
        name = Path(comparison["candidate"]).name
        path = f"{REVIEW_ROOT}/{binding['reviewSlug']}/{name}"
        digest, size = archives.figure_identity(path, package["evidenceSha256"][name])
        use["review"]["figure"] = dict(
            file=name,
            label=comparison["label"],
            caption=comparison["candidateLabel"],
            path=path,
            sha256=digest,
            bytes=size,
            url=f"/review-evidence/{digest}/{quote(name)}",
        )
        uses.append(use)
    if not uses:
        raise ValueError(f"Library export has no chapter reader: {key}")
    return uses


def library_metadata(repo, registry, admission):
    selection = json.loads(repo_file(repo, SELECTION).read_bytes(), object_pairs_hook=unique_keys)
    exports, families = {}, {}
    for path, row in admission.items():
        if not row.get("ref"):
            continue
        ref = ExportRef.model_validate(row["ref"])
        readers = [reader["family"] for reader in row["readers"]]
        native_family = ref.asset.replace(":", "-")
        families[ref.asset] = native_family if native_family in readers else readers[0]
        exports[ref.key] = (ref, path, row)

    rubric = sha256(repo_file(repo, RUBRIC_PATH).read_bytes()).hexdigest()
    archives = ReviewArchives.read(repo)
    packages = {}
    result = {"assets": {}, "workedAssets": {}, "families": families}
    for group in ("assets", "workedAssets"):
        for key, binding in selection[group].items():
            ref, path, row = exports[binding.get("export", key)]
            _, _, export = registry.resolve_export(ref.asset, ref.revision, ref.export)
            if (
                export.format != "mesh"
                or binding["sha256"] != export.sha256
                or (row["sha256"], row["bytes"]) != (export.sha256, export.bytes)
            ):
                raise ValueError(f"Changed Library geometry: {key}")
            # Four issued addresses share a mesh with a different native owner.
            aid, version = key.split("@")
            revision, port = version.split(":", 1)
            asset = registry.get(aid)
            record = repo_file(repo, asset.source_manifest)
            _, declarations = record_assets(
                json.loads(record.read_bytes(), object_pairs_hook=unique_keys), record
            )
            (owner,) = (r for r in declarations if r["assetId"] == aid)
            if key == EARLY_TORSO:
                source_ids = ["source:authored:gestational-model-early"]
                status = "provisional"
            else:
                (rev,) = (r for r in owner["revisions"] if r["revisionId"] == revision)
                source_ids, status = rev["sourceIds"], rev["status"]
            sources = [s for s in owner["sources"] if s["sourceId"] in source_ids]
            if not sources:
                raise ValueError(f"Missing Library attribution: {key}")
            entry = dict(
                asset=aid,
                title=asset.title,
                revision=revision,
                port=port,
                path=path,
                sha256=export.sha256,
                bytes=export.bytes,
                sources=sources,
                status=status,
            )
            if group == "assets":
                entry["group"] = binding["group"]
            else:
                slug = binding["reviewSlug"]
                if slug not in packages:
                    package = validate_reviews(
                        repo_file(repo, f"{REVIEW_ROOT}/{slug}/reviews.json"),
                        allow_lfs_pointers=True,
                        archives=archives,
                    )
                    if package["rubricHash"] != rubric:
                        raise ValueError(f"Outdated Library rubric: {slug}")
                    packages[slug] = package
                uses = reviewed_uses(archives, binding, key, ref, packages[slug])
                entry.update(
                    label=uses[0]["label"], workedUses=uses, reviewSlug=slug, group=uses[0]["group"]
                )
            result[group][key] = entry
    return result


def verify(repo):
    registry = AssetRegistry.load(repo)
    admission = read_library_admission(repo, registry)
    metadata = library_metadata(
        repo, registry, {p: row.to_dict() for p, row in admission.paths.items()}
    )
    print(
        "Verified ultrasound Library",
        len(metadata["assets"]),
        "exports and",
        sum(len(row["workedUses"]) for row in metadata["workedAssets"].values()),
        "reviewed uses",
    )


if __name__ == "__main__":
    verify(Path.cwd())
