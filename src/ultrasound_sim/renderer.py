"""Small, deterministic anatomy-conditioned B-mode teaching renderer.

This is an empirical/physics-inspired renderer, not an RF or full-wave solver.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


@dataclass(frozen=True)
class Ellipsoid:
    id: str
    center_mm: tuple[float, float, float]  # patient x, depth y, patient z
    radii_mm: tuple[float, float, float]
    material: str


@dataclass(frozen=True)
class Scene:
    """Analytic scene adapted from the repository's authored thyroid teaching case."""
    structures: tuple[Ellipsoid, ...]
    source: str
    case_id: str


@dataclass(frozen=True)
class Probe:
    kind: str = "linear"
    center_frequency_mhz: float = 10.0
    aperture_mm: float = 38.0
    focus_depth_mm: float = 22.0


@dataclass(frozen=True)
class Acquisition:
    # Image plane is x = plane_x_mm. Horizontal image axis follows patient +Z.
    plane_x_mm: float = -15.0
    lateral_center_z_mm: float = 0.0
    width_mm: float = 40.0
    depth_mm: float = 46.0
    pixel_mm: float = 0.15
    gain_db: float = 0.0
    dynamic_range_db: float = 60.0


@dataclass
class SimulationResult:
    bmode: np.ndarray
    envelope: np.ndarray
    segmentation: np.ndarray
    lateral_mm: np.ndarray
    depth_mm: np.ndarray
    metadata: dict[str, Any]

    def save(self, directory: str | Path) -> None:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        Image.fromarray(self.bmode, mode="L").save(out / "bmode.png")
        np.save(out / "envelope.npy", self.envelope)
        np.save(out / "segmentation.npy", self.segmentation)
        (out / "metadata.json").write_text(
            json.dumps(self.metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


MATERIALS: dict[str, dict[str, float]] = {
    "muscle": {"scatter": 0.28, "attenuation_db_cm_mhz": 0.65},
    "thyroid": {"scatter": 0.38, "attenuation_db_cm_mhz": 0.55},
    "nodule": {"scatter": 0.22, "attenuation_db_cm_mhz": 0.60},
    "skin": {"scatter": 0.32, "attenuation_db_cm_mhz": 0.45},
    "background": {"scatter": 0.20, "attenuation_db_cm_mhz": 0.55},
}


def thyroid_nodule_scene() -> Scene:
    """Use the existing thyroid-nodule teaching primitives, not a hand-drawn scan."""
    shapes = (
        Ellipsoid("strap-muscle", (0, 10, 0), (31, 2.5, 31), "muscle"),
        Ellipsoid("right-thyroid-lobe", (-15, 20, 0), (10.35, 7.5, 24), "thyroid"),
        Ellipsoid("left-thyroid-lobe", (15, 20, 0), (9.5, 7, 22), "thyroid"),
        Ellipsoid("isthmus", (0, 16, 0), (9, 1.5, 13), "thyroid"),
        Ellipsoid("tracheal-air-interface", (0, 25, 0), (8, 7, 35), "background"),
        Ellipsoid("right-carotid", (-29, 23, 0), (3.5, 3.5, 44), "background"),
        Ellipsoid("thyroid-nodule", (-15, 20, -8), (4, 5.5, 7), "nodule"),
    )
    return Scene(
        structures=shapes,
        source="experiments/ultrasound-sweep/cases/organs/playable-neck-breast.js",
        case_id="thyroid-nodule",
    )


def load_scene(path: str | Path) -> tuple[Scene, Probe, Acquisition, int]:
    """Load a self-contained scene/pose/FOV JSON experiment input."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported scene schema version")
    structures = tuple(
        Ellipsoid(
            id=item["id"],
            center_mm=tuple(item["center_mm"]),
            radii_mm=tuple(item["radii_mm"]),
            material=item["material"],
        )
        for item in data["structures"]
    )
    if not structures or len({item.id for item in structures}) != len(structures):
        raise ValueError("Scene must contain uniquely named structures")
    if any(item.material not in MATERIALS for item in structures):
        raise ValueError("Scene references an unknown material")
    return (
        Scene(structures, data["source"], data["case_id"]),
        Probe(**data["probe"]),
        Acquisition(**data["acquisition"]),
        int(data.get("seed", 42)),
    )


def _ellipsoid_mask(
    shape: Ellipsoid, plane_x: float, lateral: np.ndarray, depth: np.ndarray
) -> np.ndarray:
    cx, cy, cz = shape.center_mm
    rx, ry, rz = shape.radii_mm
    return (
        ((plane_x - cx) / rx) ** 2
        + ((depth - cy) / ry) ** 2
        + ((lateral - cz) / rz) ** 2
    ) <= 1.0


def render(
    scene: Scene, probe: Probe, acquisition: Acquisition, seed: int = 42
) -> SimulationResult:
    """Render one linear-probe section with fixed anatomy and reproducible speckle."""
    if probe.kind != "linear":
        raise ValueError("v0.1 supports linear probes only")
    if acquisition.pixel_mm <= 0 or acquisition.width_mm <= 0 or acquisition.depth_mm <= 0:
        raise ValueError("FOV and pixel spacing must be positive")
    if not 0 < acquisition.dynamic_range_db <= 100:
        raise ValueError("dynamic_range_db must be in (0, 100]")
    if probe.center_frequency_mhz <= 0 or probe.aperture_mm <= 0 or probe.focus_depth_mm <= 0:
        raise ValueError("Probe frequency, aperture and focus must be positive")

    nx = int(round(acquisition.width_mm / acquisition.pixel_mm))
    nz = int(round(acquisition.depth_mm / acquisition.pixel_mm))
    lateral_axis = (
        (np.arange(nx) - (nx - 1) / 2) * acquisition.pixel_mm
        + acquisition.lateral_center_z_mm
    )
    depth_axis = (np.arange(nz) + 0.5) * acquisition.pixel_mm
    lateral, depth = np.meshgrid(lateral_axis, depth_axis)

    # Label priority is explicit: the nodule overrides the thyroid parenchyma.
    labels = np.zeros((nz, nx), dtype=np.uint8)
    label_names = {0: "background", 1: "skin", 2: "muscle", 3: "thyroid", 4: "nodule"}
    # Superficial skin/subcutaneous interface is a documented rendering layer;
    # it is not present in the source thyroid primitives.
    labels[(depth >= 1.0) & (depth <= 2.1)] = 1
    for shape in scene.structures:
        mask = _ellipsoid_mask(shape, acquisition.plane_x_mm, lateral, depth)
        value = {"muscle": 2, "thyroid": 3, "nodule": 4, "background": 0}[shape.material]
        if value:
            labels[mask] = value

    # Hash quantized patient-space coordinates, not image pixel indices. The
    # scatter realization therefore remains attached to the anatomy for
    # parallel sections sampled on the same physical lattice.
    lattice_mm = acquisition.pixel_mm
    ix = np.full(
        (nz, nx), int(round(acquisition.plane_x_mm / lattice_mm)), dtype=np.int64
    ).view(np.uint64)
    iy = np.rint(depth / lattice_mm).astype(np.int64).view(np.uint64)
    iz = np.rint(lateral / lattice_mm).astype(np.int64).view(np.uint64)
    with np.errstate(over="ignore"):
        key = (ix * np.uint64(73856093)) ^ (iy * np.uint64(19349663))
        key ^= iz * np.uint64(83492791)
        key ^= np.uint64(seed & 0xFFFFFFFF)

        def splitmix64(value: np.ndarray) -> np.ndarray:
            value = value + np.uint64(0x9E3779B97F4A7C15)
            value = (value ^ (value >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            value = (value ^ (value >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            return value ^ (value >> np.uint64(31))

        h1 = splitmix64(key)
        h2 = splitmix64(key ^ np.uint64(0xD1B54A32D192ED03))
    u1 = np.maximum((h1 >> np.uint64(11)).astype(np.float64) / 2**53, 1e-12)
    u2 = (h2 >> np.uint64(11)).astype(np.float64) / 2**53
    radius = np.sqrt(-2.0 * np.log(u1))
    raw = (
        radius * np.cos(2 * np.pi * u2)
        + 1j * radius * np.sin(2 * np.pi * u2)
    ) / np.sqrt(2)

    # Approximate depth-varying lateral beam width: narrowest near focus.
    focus = probe.focus_depth_mm
    lateral_sigma_px = np.clip(
        (1.25 + 0.035 * np.abs(depth_axis - focus)) / acquisition.pixel_mm, 1.0, 5.0
    )
    correlated = np.empty_like(raw)
    for row in range(nz):
        correlated[row] = gaussian_filter(
            raw[row].real, lateral_sigma_px[row]
        ) + 1j * gaussian_filter(raw[row].imag, lateral_sigma_px[row])
    correlated = gaussian_filter(correlated.real, (0.7, 0.0)) + 1j * gaussian_filter(
        correlated.imag, (0.7, 0.0)
    )
    amplitude = np.full(
        (nz, nx), MATERIALS["background"]["scatter"], dtype=np.float32
    )
    for label, material in ((1, "skin"), (2, "muscle"), (3, "thyroid"), (4, "nodule")):
        amplitude[labels == label] = MATERIALS[material]["scatter"]
    envelope = np.abs(correlated) * amplitude

    # Bright echoes at tissue boundaries, derived from label transitions.
    boundary = np.zeros_like(envelope)
    for axis in (0, 1):
        transitions = (
            labels[1:, :] != labels[:-1, :]
            if axis == 0
            else labels[:, 1:] != labels[:, :-1]
        )
        if axis == 0:
            boundary[1:, :] += transitions * 0.65
        else:
            boundary[:, 1:] += transitions * 0.42
    envelope += gaussian_filter(boundary, (0.45, 0.7))

    # Two-way attenuation in dB: amplitude loss = 10^(-2 alpha f z / 20).
    alpha_map = np.full(
        (nz, nx), MATERIALS["background"]["attenuation_db_cm_mhz"]
    )
    for label, material in ((1, "skin"), (2, "muscle"), (3, "thyroid"), (4, "nodule")):
        alpha_map[labels == label] = MATERIALS[material]["attenuation_db_cm_mhz"]
    cumulative = np.cumsum(alpha_map, axis=0) * acquisition.pixel_mm / 10.0
    cumulative *= probe.center_frequency_mhz
    attenuation = 10 ** (-cumulative / 10.0)
    envelope *= attenuation

    # The tracheal interface is retained for future midline views. This
    # longitudinal right-lobe plane does not intersect it.
    trachea = next(
        (item for item in scene.structures if item.id == "tracheal-air-interface"),
        None,
    )
    if trachea is not None:
        trachea_mask = _ellipsoid_mask(
            trachea, acquisition.plane_x_mm, lateral, depth
        )
        if trachea_mask.any():
            front = np.argmax(trachea_mask, axis=0)
            for col in np.flatnonzero(trachea_mask.any(axis=0)):
                start = front[col]
                envelope[start, col] += 1.5
                envelope[start + 1 :, col] *= 0.08

    focal_gain = np.exp(-0.5 * ((depth - focus) / max(5.0, focus * 0.28)) ** 2)
    envelope *= 0.82 + 0.18 * focal_gain
    envelope *= 10 ** (acquisition.gain_db / 20.0)
    # Fixed reference scale preserves the effect of gain changes; do not
    # normalize each frame independently.
    envelope /= 0.65
    db = 20.0 * np.log10(np.maximum(envelope, 1e-5))
    floor = -acquisition.dynamic_range_db
    bmode = np.clip((db - floor) / -floor * 255.0, 0, 255).astype(np.uint8)

    scene_record = {
        "case_id": scene.case_id,
        "source": scene.source,
        "structures": [asdict(structure) for structure in scene.structures],
    }
    scene_hash = hashlib.sha256(
        json.dumps(scene_record, sort_keys=True).encode()
    ).hexdigest()
    config = {
        "scene_sha256": scene_hash,
        "probe": asdict(probe),
        "acquisition": asdict(acquisition),
        "seed": seed,
        "backend": "native_approximate",
        "backend_version": "0.1.0",
    }
    config_hash = hashlib.sha256(
        json.dumps(config, sort_keys=True).encode()
    ).hexdigest()
    return SimulationResult(
        bmode=bmode,
        envelope=envelope.astype(np.float32),
        segmentation=labels,
        lateral_mm=lateral_axis,
        depth_mm=depth_axis,
        metadata={
            "schema_version": 1,
            "case_id": scene.case_id,
            "source_asset": scene.source,
            "view": "right thyroid lobe longitudinal section",
            "plane": {"normal_axis": "patient_x", "x_mm": acquisition.plane_x_mm},
            "fov": {"width_mm": acquisition.width_mm, "depth_mm": acquisition.depth_mm},
            "pixel_spacing_mm": acquisition.pixel_mm,
            "shape_depth_lateral": list(bmode.shape),
            "label_names": {str(k): v for k, v in label_names.items()},
            "seed": seed,
            "probe": asdict(probe),
            "acquisition": asdict(acquisition),
            "backend": "native_approximate",
            "rf_available": False,
            "envelope_representation": "relative linear envelope before log compression",
            "clinical_validation": False,
            "config_sha256": config_hash,
            "scene_sha256": scene_hash,
            "scatter_field": "patient-coordinate hash lattice",
            "envelope_reference_scale": 0.65,
            "limitations": [
                "Empirical complex-speckle and PSF approximation; not a pulse-echo RF solver.",
                "Single 2D section through authored ellipsoidal teaching primitives.",
                "Skin layer is an illustrative near-field addition, not part of the source geometry.",
                "No refraction, realistic transducer element delays, nonlinear propagation or calibrated tissue constants.",
            ],
        },
    )
