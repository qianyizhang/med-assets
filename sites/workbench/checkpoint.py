"""Identify Workbench source changes and the independently committed Wave 5 checkpoint."""

import os
import subprocess
from hashlib import sha256

WAVE_LOCK = "records/campaigns/ultrasound-refinement/wave-5-metadata.json"
CHECKPOINT_URL = "/_workbench/checkpoint.json"
BUILD_SOURCE_PATHS = (
    "sites/workbench",
    "experiments/ultrasound-sweep",
    "packages/ultrasound-runtime",
    "lessons/ultrasound-anatomy/visits",
    "src/med_assets",
    "src/assetkit",
    "transport/collection-archives.json",
    "transport/collection-members",
    "transport/tools",
    WAVE_LOCK,
)


def changed_build_inputs(repo, asset_paths):
    """Inspect local runtime inputs and the specific asset files read by the builder."""
    paths = (*BUILD_SOURCE_PATHS, *sorted(asset_paths))
    # Git status can report hydrated LFS files whose cleaned bytes match HEAD.
    queries = (
        ("diff", "--no-renames", "--name-only", "-z", "HEAD"),
        ("diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD"),
        ("ls-files", "--others", "--exclude-standard", "-z"),
    )
    modified = set()
    for query in queries:
        names = subprocess.check_output(
            ["git", "--literal-pathspecs", *query, "--", *paths], cwd=repo
        )
        modified.update(os.fsdecode(name) for name in names.split(b"\0") if name)
    return sorted(modified)


def committed_checkpoint(repo):
    # Resolve the revision first so the identity and bytes come from one commit.
    revision = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", WAVE_LOCK], cwd=repo, text=True
    ).strip()
    payload = subprocess.check_output(["git", "show", f"{revision}:{WAVE_LOCK}"], cwd=repo)
    return {"revision": revision, "sha256": sha256(payload).hexdigest()}
