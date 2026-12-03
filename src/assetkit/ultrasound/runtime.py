"""Locate the shared browser player sources for an explicit repository root."""

from med_assets.artifacts import repo_file

RUNTIME_PACKAGE = "packages/ultrasound-runtime"

STANDALONE_FILES = (
    "index.html",
    "study.css",
    "study.js",
    "study-picker.js",
    "scene.js",
    "anatomy-pose.js",
    "anatomy-poses.json",
    "probe-steering.js",
)


def runtime_file(repo, name):
    return repo_file(repo, f"{RUNTIME_PACKAGE}/{name}")
