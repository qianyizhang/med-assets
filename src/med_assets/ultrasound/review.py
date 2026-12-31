"""Validate retained ultrasound workbench review packages."""

import json
from hashlib import sha256

from ..artifacts import HEX64, POINTER_PREFIX, parse_pointer, repo_file, unique_keys

AXES = frozenset({"fidelity", "form", "readability", "economy"})
MAX_AXIS_SCORE = 4
RUBRIC_PATH = "docs/guides/asset-quality.md"


def review_images(record):
    """Return the witnesses named in a workbench review's matched views."""
    comparison = record.get("comparison", {})
    return tuple(
        dict.fromkeys(
            view[field]
            for view in [comparison, *comparison.get("views", [])]
            for field in ("baseline", "candidate", "original")
            if field in view
        )
    )


def validate_reviews(path, *, allow_lfs_pointers=False, archives=None):
    """Validate retained assessments and their witnesses, independent of qualification status."""
    document = json.loads(path.read_text(), object_pairs_hook=unique_keys)
    if document.get("version") != 1 or not isinstance(document.get("records"), list):
        raise ValueError(f"Invalid asset review package: {path}")
    expected = document.get("evidenceSha256", {})
    if not isinstance(expected, dict):
        raise ValueError(f"Invalid asset review evidence identities: {path}")
    folder = path.parent.resolve()
    files = {}
    bindings = []
    for record in document["records"]:
        if not all(
            record.get(key)
            for key in ("case", "part", "task", "revision", "rubric", "reviewer", "reviewedOn")
        ):
            raise ValueError(f"Incomplete asset review identity: {path}")
        extra = record.get("additionalUses", [])
        chapter_mesh_review = "chapterSha256" in record or (
            "meshSha256" in record and record.get("source") != "sweep"
        )
        if chapter_mesh_review and (
            record.get("source") != "case"
            or not record.get("chapter")
            or extra
            or record.get("occurrence", 1) != 1
            or not all(
                isinstance(value, str) and HEX64.fullmatch(value)
                for value in (
                    record.get("meshSha256"),
                    record.get("chapterSha256"),
                    document.get("rubricHash"),
                )
            )
        ):
            raise ValueError(f"Invalid chapter mesh review binding: {path}")
        if not record.get("meshSha256"):
            raise ValueError(f"Missing review mesh identity: {path}")
        base = {key: value for key, value in record.items() if key != "additionalUses"}
        bindings.append(base)
        for use in extra:
            if not use.get("case") or use.keys() - {"case", "chapter"}:
                raise ValueError(f"Invalid additional asset review use: {path}")
            bindings.append(base | use)
        scores = record.get("scores", {})
        if scores.keys() - AXES:
            raise ValueError(f"Unknown asset review axis: {path}")
        for axis, grade in scores.items():
            if grade is not None and (
                type(grade) is not int
                or not 0 <= grade <= MAX_AXIS_SCORE
                or not record.get("scoreEvidence", {}).get(axis)
            ):
                raise ValueError(f"Unsubstantiated asset review score: {path} / {axis}")
        for image in review_images(record):
            try:
                media = repo_file(path.parents[2], image, exists=archives is None)
            except ValueError as exc:
                raise ValueError(f"Missing or unbound asset review image: {image}") from exc
            if not media.is_relative_to(folder):
                raise ValueError(f"Missing or unbound asset review image: {image}")
            if media not in files:
                name = media.relative_to(folder).as_posix()
                if not media.exists():
                    files[media] = archives.digest(media, expected.get(name))
                    continue
                raw = media.read_bytes()
                if allow_lfs_pointers and raw.startswith(POINTER_PREFIX):
                    digest, size = parse_pointer(raw)
                else:
                    digest, size = sha256(raw).hexdigest(), len(raw)
                if archives is not None and media in archives.members:
                    archives.digest(media, expected.get(name), size)
                files[media] = digest
    actual = {media.relative_to(folder).as_posix(): digest for media, digest in files.items()}
    if expected != actual:
        raise ValueError(f"Asset review evidence identity mismatch: {path}")
    return document | {"records": bindings}
