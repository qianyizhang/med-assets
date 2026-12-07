"""Objective checks for the thyroid B-mode rendering pilot."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .renderer import Acquisition, Probe, Scene, render, thyroid_nodule_scene


def evaluate_thyroid_nodule(
    seed: int = 42,
    scene: Scene | None = None,
    probe: Probe | None = None,
    acquisition: Acquisition | None = None,
) -> dict:
    scene = scene or thyroid_nodule_scene()
    probe = probe or Probe()
    acquisition = acquisition or Acquisition()
    result = render(scene, probe, acquisition, seed=seed)
    labels = result.segmentation
    display = result.bmode.astype(np.float32)
    nodule, thyroid = labels == 5, labels == 4
    muscle = labels == 3
    if not nodule.any() or not thyroid.any() or not muscle.any():
        raise ValueError("Expected muscle, thyroid and nodule labels in the selected view")
    mean_nodule = float(display[nodule].mean())
    mean_thyroid = float(display[thyroid].mean())
    mean_muscle = float(display[muscle].mean())
    image_bytes = Image.fromarray(result.bmode, mode="L").tobytes()
    return {
        "benchmark": "thyroid-nodule-longitudinal-smoke-v0.2",
        "seed": seed,
        "image_shape_depth_lateral": list(result.bmode.shape),
        "image_sha256": hashlib.sha256(image_bytes).hexdigest(),
        "segmentation_pixels": {
            "muscle": int(muscle.sum()),
            "thyroid": int(thyroid.sum()),
            "nodule": int(nodule.sum()),
        },
        "display_intensity_mean": {
            "muscle": round(mean_muscle, 3),
            "thyroid": round(mean_thyroid, 3),
            "nodule": round(mean_nodule, 3),
            "nodule_to_thyroid_ratio": round(mean_nodule / max(mean_thyroid, 1e-6), 4),
            "thyroid_to_muscle_ratio": round(mean_thyroid / max(mean_muscle, 1e-6), 4),
        },
        "texture": {
            "thyroid_envelope_cv": round(
                float(result.envelope[thyroid].std() / max(result.envelope[thyroid].mean(), 1e-8)), 4
            ),
            "nodule_envelope_cv": round(
                float(result.envelope[nodule].std() / max(result.envelope[nodule].mean(), 1e-8)), 4
            ),
        },
        "checks": {
            "finite_image": bool(np.isfinite(result.bmode).all()),
            "nodule_present": bool(nodule.sum() > 100),
            "nodule_hypoechoic": bool(mean_nodule < mean_thyroid),
            "thyroid_more_echogenic_than_muscle": bool(mean_thyroid > mean_muscle),
            "display_range_valid": bool(result.bmode.min() >= 0 and result.bmode.max() <= 255),
            "nonzero_texture_variance": bool(float(result.envelope[thyroid].std()) > 0),
        },
        "interpretation": (
            "Qualitative renderer regression checks; not calibrated acoustic measurements "
            "or clinical validation."
        ),
    }


def write_evaluation(
    directory: str | Path,
    seed: int = 42,
    scene: Scene | None = None,
    probe: Probe | None = None,
    acquisition: Acquisition | None = None,
) -> dict:
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    report = evaluate_thyroid_nodule(seed, scene, probe, acquisition)
    (out / "metrics.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report
