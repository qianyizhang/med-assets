"""One private Three.js installation, verified against the existing viewer lock."""

import json
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys

VIEWER = Path(".local/viewer-inputs")


def viewer_lock(repo: Path) -> dict:
    return json.loads(
        repo_file(repo, "sites/anatomy-gallery/viewer.lock.json").read_bytes(),
        object_pairs_hook=unique_keys,
    )
