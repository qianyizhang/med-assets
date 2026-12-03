"""Locate and verify the lesson's authored Worked visits and their JavaScript inputs."""

import json
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys, verify_payload

from .schema import slug
from .study_paths import check_membership

VISITS = "lessons/ultrasound-anatomy/visits"
CAROTID_RATIOS = f"{VISITS}/shared/carotid-ratios.js"


def visit_path(repo: Path, name: str) -> Path:
    return repo_file(repo, f"{VISITS}/{slug(name)}/visit.json")


def check_visit_membership(repo: Path, expected) -> None:
    actual = {path.parent.name for path in (repo / VISITS).glob("*/visit.json")}
    check_membership("Authored Worked declarations", expected, actual)


def _script(folder: Path, name: str, claim):
    path = repo_file(folder, name)
    return verify_payload(path, {**claim, "path": str(path)})


def visit_inputs(repo: Path, expected) -> set[Path]:
    """Return the complete approved input set, including pinned shared adapter files."""
    check_visit_membership(repo, expected)
    files = set()
    for name in expected:
        manifest = visit_path(repo, name)
        files.add(manifest)
        declaration = json.loads(manifest.read_bytes(), object_pairs_hook=unique_keys)
        if declaration["record"]["id"] != name:
            raise ValueError(f"Worked visit owner differs from its directory: {name}")
        if shared := declaration.get("adapter"):
            local = repo_file(manifest.parent, "acquisition.js", exists=False)
            if local.exists():
                raise ValueError(f"Choose a local or shared adapter for {name}")
            files.add(_script(repo, shared["source"], shared))
        else:
            files.add(repo_file(manifest.parent, "acquisition.js"))
        for filename, claim in declaration.get("modules", {}).items():
            source = claim.get("source")
            files.add(
                _script(repo, source, claim)
                if source
                else _script(manifest.parent, filename, claim)
            )
    return files
