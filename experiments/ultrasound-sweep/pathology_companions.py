"""Pathology scene bindings for frozen study generators."""

from pathlib import Path

from assetkit.ultrasound.pathology import RUNTIME as RUNTIME, bind_pathology as bind_scene

REPO = Path(__file__).resolve().parents[2]


def bind_pathology(destination, evidence, consumer, *, repo=REPO):
    return bind_scene(repo, destination, evidence, consumer)
