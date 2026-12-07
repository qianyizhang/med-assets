"""Small objective checks for the thyroid teaching render."""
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
    nodule = labels == 4
    thyroid = labels == 3
    if not nodule.any() or not thyroid.any():
        raise ValueError("Expected thyroid and nodule labels in the selected view")
    mean_nodule = float(display[nodule].mean())
    mean_thyroid = float(display[thyroid].mean())
    image_bytes = Image.fromarray(result.bmode, mode="L").tobytes()
    return {
        "benchmark": "thyroid-nodule-longitudinal-smoke-v0.1",
        "seed": seed,
        "image_shape_depth_lateral": list(result.bmode.shape),
        "image_sha256": hashlib.sha256(image_bytes).hexdigest(),
        "segmentation_pixels": {
            "muscle": int(np.count_nonzero(labels == 2)),
            "thyroid": int(np.count_nonzero(thyroid)),
            "nodule": int(np.count_nonzero(nodule)),
        },
        "display_intensity_mean": {
            "thyroid": round(mean_thyroid, 3),
            "nodule": round(mean_nodule, 3),
            "nodule_to_thyroid_ratio": round(mean_nodule / max(mean_thyroid, 1e-6), 4),
        },
        "checks": {
            "finite_image": bool(np.isfinite(result.bmode).all()),
            "nodule_present": bool(nodule.sum() > 100),
            "nodule_darker_than_parenchyma": bool(mean_nodule < mean_thyroid),
            "display_range_valid": bool(result.bmode.min() >= 0 and result.bmode.max() <= 255),
        },
        "interpretation": (
            "Smoke/evidence metrics for a deterministic educational render; "
            "not a calibrated acoustic or clinical fidelity score."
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
