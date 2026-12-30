"""Read-only reuse check for a proposed mesh before it has a package or revision."""

from pathlib import Path

from .blobs import verify
from .comparison import READERS, Row, compare, near_candidate, projection_match, sketch, surface
from .errors import AssetKitError
from .similarity import entries


def check_reuse(repo: Path, library: Row, path: str, *, base: str | None = None) -> Row:
    blob = verify(repo, path)
    if blob.status != "hydrated":
        raise AssetKitError(f"Expected a hydrated candidate, got {blob.status}: {path}")
    fmt = Path(blob.path).suffix.lower().lstrip(".")
    if fmt not in READERS:
        raise AssetKitError(f"Unsupported surface format: {fmt}")
    candidate = dict(
        path=blob.path, sha256=blob.sha256, bytes=blob.bytes, storage="verified", format=fmt
    )
    proposal = surface(repo, candidate)
    shape = sketch(proposal)
    index = entries(repo, library, screen=True)
    if base is not None and base not in index:
        raise AssetKitError(f"Unknown base export: {base}")
    owners = {item["id"]: item["owner"] for item in library["items"] if item.get("owner")}
    derived: dict[str, set[str]] = {}
    for entry in index.values():
        for source in entry.row["upstream"]:
            origin = f"{source['asset']}@{source['revision']}:{source['export']}"
            derived.setdefault(origin, set()).add(entry.row["key"])
    matches: list[Row] = []
    for key, entry in index.items():
        export = entry.row
        other = entry.shape
        exact = blob.sha256 == export["sha256"] and blob.bytes == export["bytes"]
        overlap = projection_match(shape, other) if other else None
        named = bool(
            other
            and (
                shape.names & other.names
                or shape.components & other.components
                or near_candidate(shape, other)
            )
        )
        if not (
            exact
            or key == base
            or named
            or (other and shape.faces == other.faces)
            or (overlap is not None and overlap >= 0.9)
        ):
            continue
        fit = compare(surface(repo, export), proposal) if other else None
        if not (
            exact
            or key == base
            or (fit and (fit["faces"] or fit["nearError"] is not None))
            or (overlap is not None and overlap >= 0.9)
        ):
            continue
        matches.append(
            dict(
                key=key,
                owner=owners[entry.asset],
                status=export["status"],
                storage=export["storage"],
                sameBytes=exact,
                geometry=fit["result"] if fit else "unavailable",
                viewOverlap=round(overlap, 3) if overlap is not None else None,
                relationship=fit["relationship"] if fit else "Unavailable",
                differences=fit["differences"] if fit else [],
                matchedTriangles=fit["faces"] if fit else None,
                baseTriangles=other.faces if other else None,
                candidateContained=bool(fit and not fit["onlyB"]),
                frame=export["frame"],
                uses=export["uses"],
                tasks=[r["task"] for r in export["reviews"]],
                upstream=export["upstream"],
                derived=sorted(derived.get(key, set())),
            )
        )
    matches.sort(
        key=lambda m: (
            m["key"] != base,
            not m["sameBytes"],
            not m["candidateContained"],
            m["status"] != "maintained",
            -(m["matchedTriangles"] or 0),
            m["key"],
        )
    )
    return dict(
        candidate=blob.to_dict(),
        triangles=shape.faces,
        base=base,
        scanned=len(index),
        measured=sum(bool(e.shape) for e in index.values()),
        matches=matches,
        limits="Rest surfaces only. Verify frame, laterality, motion, rights and teaching use. Missing or unconfirmed matches do not authorize a new asset.",
    )
