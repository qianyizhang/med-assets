"""Classify search results that have no declared package export."""

from pathlib import Path

from .discovery import SKIP_DIRS


def unregistered(repo: Path, owned: set[str]) -> list[dict[str, str]]:
    """Classify remaining material without synthesizing revisions from directory names."""
    import json

    from med_assets.artifacts import unique_keys

    from .gallery import ADMISSION, retained_delivery_glbs

    def read(path: Path):
        return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)

    archive = repo / "lessons/body-systems/backup-sha256.txt"
    members = {s[66:] for s in archive.read_text().splitlines()} if archive.exists() else set()
    sources = set()
    for entry in owned:
        if entry.endswith("/asset.record.json"):
            for a in read(repo / entry)["assets"]:
                for src in a.get("sources", []):
                    if isinstance(src.get("path"), str):
                        sources.add((Path(entry).parent / src["path"]).as_posix())
    dispositions = read(repo / ADMISSION)["paths"] if (repo / ADMISSION).is_file() else {}
    issued = retained_delivery_glbs(repo)
    files = set(issued) | {p for p in members if p.startswith(("models/", "assemblies/"))}
    for root in ("models", "assemblies", "heart", "body", "diagrams"):
        if (repo / root).is_symlink():
            continue
        for base, dirs, names in (repo / root).walk():
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            files.update(
                (base / n).relative_to(repo).as_posix()
                for n in names
                if not (base / n).is_symlink()
            )
    result = []
    for path in sorted(files - owned):
        if path.startswith("diagrams/") and path.endswith(".svg"):
            role = "Diagram export" if "/exports/" in path else "Diagram source"
        elif Path(path).suffix.lower() not in {".glb", ".gltf", ".blend", ".stl", ".obj", ".mesh"}:
            continue
        elif path in members:
            role = "Teaching archive"
        elif path in sources:
            role = "Package source"
        elif path in issued:
            role = "Delivery only"
        elif entry := dispositions.get(path, {}).get("disposition"):
            role = entry["kind"].capitalize()
        elif path.startswith("heart/Cardiac_Atlas/exports/STL_RAS_mm/"):
            role = "Atlas input"
        else:
            role = "Review ownership"
        file = repo / path
        if file.resolve() != file:
            continue
        local = file.is_file()
        availability = "Local" if local else "Delivery only" if path in issued else "Archived"
        if local:
            with file.open("rb") as stream:
                if stream.read(42).startswith(b"version https://git-lfs.github.com/spec/v1"):
                    availability = "LFS pointer"
        result.append(dict(path=path, role=role, availability=availability))
    return result
