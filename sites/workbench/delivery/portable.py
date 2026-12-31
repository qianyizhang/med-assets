"""Compile the same relative-path player for local packaging and hosted builds."""

import os
import subprocess
import sys
from pathlib import Path

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.viewer import viewer_lock

from ..regional_player import REPO, viewer_files
from .packs import digest

# Retain the prior player's model credits at the portable viewer's existing notices URL.
MODEL_NOTICES = (
    "body/anatomy-workshop-r1/docs/licenses/NOTICE.md",
    "body/anatomy-workshop-r1/docs/licenses/TotalSegmentator-v2.0.1-LICENSE.txt",
    "body/anatomy-workshop-r1/docs/licenses/CC-BY-4.0.txt",
    "models/skin/exports/bp3d-envelope-r01/ATTRIBUTION.md",
    "models/breasts_hra/exports/source-candidate-02/ATTRIBUTION.md",
    "models/lymph_node/ATTRIBUTION.md",
    "models/placenta/ATTRIBUTION.md",
    "sources/licenses/CC-BY-SA-3.0.txt",
)

# The original source label is part of the issued notice bytes.
NOTICE_LABELS = {
    "sources/licenses/CC-BY-SA-3.0.txt": "experiments/ultrasound-sweep/cardiac/CC-BY-SA-3.0.txt",
}


def model_notices() -> bytes:
    return b"\n\n".join(
        NOTICE_LABELS.get(name, name).encode() + b"\n\n" + repo_file(REPO, name).read_bytes()
        for name in MODEL_NOTICES
    )


def compile_player(viewer: Path, tmp: Path, lock: dict | None) -> tuple[Path, bytes]:
    modules = tmp / "viewer"
    modules.mkdir()
    for name, raw in viewer_files(viewer).items():
        (modules / Path(name).name).write_bytes(raw)
    license_item = next(x for x in viewer_lock(REPO)["resources"] if x["path"] == "vendor/LICENSE")
    license_text = verify_bytes(repo_file(viewer, license_item["path"]).read_bytes(), license_item)
    build = tmp / "build"
    subprocess.run(
        [
            str(REPO / "node_modules/.bin/vite"),
            "build",
            "--mode",
            "portable",
            "--outDir",
            str(build),
        ],
        cwd=REPO / "sites/workbench/guides",
        env={
            **os.environ,
            "GUIDES_CANDIDATE": lock["study"] if lock else "",
            "GUIDES_VIEWER": str(modules / "three.module.js"),
        },
        check=True,
        stdout=sys.stderr,
    )
    notices = (
        license_text + b"\n\nUltrasound Anatomy - model notices and licenses\n\n" + model_notices()
    )
    return build, notices


def player_files(assets: dict[str, bytes], manifest: bytes) -> dict[str, bytes]:
    files = {
        name: data
        for name, data in assets.items()
        if name.startswith("assets/") and not name.endswith("-renderer.txt")
    }
    html = assets["index.html"].decode()
    if html.count("</head>") != 1 or 'src="./assets/' not in html or "scanner/index.html" in assets:
        raise ValueError("Expected the standalone, relative-path Guides build")
    files["index.html"] = html.replace(
        "</head>", f'<meta name="guides-release" content="{digest(manifest)}"></head>'
    ).encode()
    files["release.json"] = manifest
    return files
