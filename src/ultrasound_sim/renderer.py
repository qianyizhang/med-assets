"""Anatomy-conditioned B-mode renderer with scanner-like speckle and display.

Educational approximation. This is not a calibrated RF or full-wave solver.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, maximum_filter

from .geometry import MeshSection, load_thyroid_mesh_section


@dataclass(frozen=True)
class Ellipsoid:
    id: str
    center_mm: tuple[float, float, float]
    radii_mm: tuple[float, float, float]
    material: str


@dataclass(frozen=True)
class Scene:
    structures: tuple[Ellipsoid, ...]
    source: str
    case_id: str
    mesh_section: MeshSection | None = None


@dataclass(frozen=True)
class Probe:
    kind: str = "linear"
    center_frequency_mhz: float = 12.0
    aperture_mm: float = 38.0
    focus_depth_mm: float = 22.0


@dataclass(frozen=True)
class Acquisition:
    plane_x_mm: float = -15.0
    lateral_center_z_mm: float = 0.0
    width_mm: float = 48.0
    depth_mm: float = 40.0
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
        self.save_display(out / "display.png")
        np.save(out / "envelope.npy", self.envelope)
        np.save(out / "segmentation.npy", self.segmentation)
        (out / "metadata.json").write_text(
            json.dumps(self.metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    def save_display(self, path: str | Path) -> None:
        """Save a scanner-style viewport; raw B-mode pixels remain in bmode.png."""
        image = Image.fromarray(self.bmode, mode="L")
        target_w, target_h = 760, 590
        scale = min(target_w / image.width, target_h / image.height)
        resized = image.resize(
            (round(image.width * scale), round(image.height * scale)),
            Image.Resampling.BILINEAR,
        )
        canvas = Image.new("RGB", (900, 700), (0, 0, 0))
        x0, y0 = 76, 76
        canvas.paste(resized.convert("RGB"), (x0, y0))
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.load_default()
        draw.text(
            (24, 14),
            f"{self.metadata['probe']['center_frequency_mhz']:g} MHz   B-MODE",
            fill=(230, 230, 230),
            font=font,
        )
        draw.text(
            (24, 29),
            f"LINEAR   GAIN {self.metadata['acquisition']['gain_db']:g} dB",
            fill=(180, 180, 180),
            font=font,
        )
        draw.text(
            (24, 44),
            f"DYN {self.metadata['acquisition']['dynamic_range_db']:g} dB",
            fill=(180, 180, 180),
            font=font,
        )
        ruler_x = x0 + resized.width + 16
        draw.line((ruler_x, y0, ruler_x, y0 + resized.height), fill=(155, 155, 155), width=1)
        for mm in range(0, int(self.metadata["fov"]["depth_mm"]) + 1, 5):
            yy = y0 + round(mm / self.metadata["fov"]["depth_mm"] * resized.height)
            draw.line(
                (ruler_x, yy, ruler_x + (9 if mm % 10 == 0 else 4), yy),
                fill=(175, 175, 175),
                width=1,
            )
            if mm % 10 == 0:
                draw.text((ruler_x + 12, yy - 5), str(mm), fill=(175, 175, 175), font=font)
        bar_x, bar_y = 24, 88
        for i in range(100):
            shade = 255 - round(i * 255 / 99)
            draw.line(
                (bar_x, bar_y + i * 3, bar_x + 10, bar_y + i * 3),
                fill=(shade, shade, shade),
            )
        draw.text((24, 404), "EDU SIM", fill=(130, 130, 130), font=font)
        canvas.save(path)


# Effective appearance parameters; attenuation and impedance are illustrative tissue priors.
MATERIALS: dict[str, dict[str, float]] = {
    "muscle": {"scatter": 0.055, "attenuation_db_cm_mhz": 0.65, "impedance_mrayl": 1.70},
    "thyroid": {"scatter": 0.55, "attenuation_db_cm_mhz": 0.55, "impedance_mrayl": 1.70},
    "nodule": {"scatter": 0.28, "attenuation_db_cm_mhz": 0.58, "impedance_mrayl": 1.66},
    "skin": {"scatter": 0.09, "attenuation_db_cm_mhz": 0.45, "impedance_mrayl": 1.60},
    "fat": {"scatter": 0.05, "attenuation_db_cm_mhz": 0.48, "impedance_mrayl": 1.38},
    "background": {"scatter": 0.04, "attenuation_db_cm_mhz": 0.55, "impedance_mrayl": 1.50},
}
LABEL_NAMES = {0: "background", 1: "skin", 2: "fat", 3: "muscle", 4: "thyroid", 5: "nodule", 6: "echogenic_foci"}
LABEL_MATERIAL = {1: "skin", 2: "fat", 3: "muscle", 4: "thyroid", 5: "nodule", 6: "nodule"}


def thyroid_nodule_scene() -> Scene:
    """Adapt the repository's existing thyroid-nodule teaching geometry."""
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
        shapes,
        "experiments/ultrasound-sweep/cases/organs/playable-neck-breast.js",
        "thyroid-nodule",
    )


def load_scene(
    path: str | Path, *, load_mesh_geometry: bool = False
) -> tuple[Scene, Probe, Acquisition, int]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported scene schema version")
    structures = tuple(
        Ellipsoid(
            item["id"],
            tuple(item["center_mm"]),
            tuple(item["radii_mm"]),
            item["material"],
        )
        for item in data["structures"]
    )
    if not structures or len({item.id for item in structures}) != len(structures):
        raise ValueError("Scene must contain uniquely named structures")
    if any(
        item.material not in {"muscle", "thyroid", "nodule", "background"}
        for item in structures
    ):
        raise ValueError("Scene references an unknown material")
    probe = Probe(**data["probe"])
    acquisition = Acquisition(**data["acquisition"])
    mesh_section = None
    if load_mesh_geometry:
        mesh_config = data.get("mesh_geometry")
        if not mesh_config:
            raise ValueError("load_mesh_geometry=True requires mesh_geometry in the scene config")
        repo_root = Path(path).resolve().parents[3]
        def resolve_mesh(key: str) -> Path:
            mesh_path = repo_root / mesh_config[key]
            if not mesh_path.is_file():
                raise FileNotFoundError(
                    f"Required governed mesh is not hydrated: {mesh_path}. "
                    "Run git lfs pull for the thyroid mesh inputs."
                )
            return mesh_path
        mesh_section = load_thyroid_mesh_section(
            thyroid_path=resolve_mesh("thyroid"),
            nodule_path=resolve_mesh("nodule"),
            foci_path=resolve_mesh("foci") if mesh_config.get("foci") else None,
            ras_mm_from_voxel=mesh_config["ras_mm_from_voxel"],
            plane_x_ras_mm=float(mesh_config["plane_x_ras_mm"]),
            lateral_center_ras_z_mm=float(mesh_config["lateral_center_ras_z_mm"]),
            width_mm=acquisition.width_mm,
            depth_mm=acquisition.depth_mm,
            pixel_mm=acquisition.pixel_mm,
            depth_surface_offset_mm=float(mesh_config.get("depth_surface_offset_mm", 1.5)),
        )
    return (
        Scene(structures, data["source"], data["case_id"], mesh_section),
        probe,
        acquisition,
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


def _hash_complex_field(
    plane_x: float,
    lateral: np.ndarray,
    depth: np.ndarray,
    pitch: float,
    seed: int,
) -> np.ndarray:
    """Coordinate-locked complex Gaussian field; adjacent views share scatterers."""
    ix = np.full(lateral.shape, int(round(plane_x / pitch)), dtype=np.int64).view(np.uint64)
    iy = np.rint(depth / pitch).astype(np.int64).view(np.uint64)
    iz = np.rint(lateral / pitch).astype(np.int64).view(np.uint64)
    with np.errstate(over="ignore"):
        key = (
            ix * np.uint64(73856093)
            ^ iy * np.uint64(19349663)
            ^ iz * np.uint64(83492791)
            ^ np.uint64(seed & 0xFFFFFFFF)
        )

        def mix(value: np.ndarray) -> np.ndarray:
            value = value + np.uint64(0x9E3779B97F4A7C15)
            value = (value ^ (value >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            value = (value ^ (value >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            return value ^ (value >> np.uint64(31))

        a, b = mix(key), mix(key ^ np.uint64(0xD1B54A32D192ED03))
    u1 = np.maximum((a >> np.uint64(11)).astype(np.float64) / 2**53, 1e-12)
    u2 = (b >> np.uint64(11)).astype(np.float64) / 2**53
    radius = np.sqrt(-2.0 * np.log(u1))
    return (
        radius * np.cos(2 * np.pi * u2) + 1j * radius * np.sin(2 * np.pi * u2)
    ) / np.sqrt(2.0)


def _interface_echo(labels: np.ndarray, pitch: float) -> np.ndarray:
    """Approximate specular echoes, weighted by impedance contrast and interface orientation."""
    echo = np.zeros(labels.shape, dtype=np.float32)
    for axis, weight in ((0, 1.0), (1, 0.28)):
        a = np.take(labels, range(1, labels.shape[axis]), axis=axis)
        b = np.take(labels, range(labels.shape[axis] - 1), axis=axis)
        changed = a != b
        if axis == 0:
            for i, j in zip(*np.nonzero(changed), strict=True):
                first = LABEL_MATERIAL.get(int(a[i, j]), "background")
                second = LABEL_MATERIAL.get(int(b[i, j]), "background")
                z1 = MATERIALS[first]["impedance_mrayl"]
                z2 = MATERIALS[second]["impedance_mrayl"]
                reflection = abs((z2 - z1) / (z2 + z1))
                echo[i + 1, j] += weight * (3.0 * reflection)
        else:
            for i, j in zip(*np.nonzero(changed), strict=True):
                first = LABEL_MATERIAL.get(int(a[i, j]), "background")
                second = LABEL_MATERIAL.get(int(b[i, j]), "background")
                z1 = MATERIALS[first]["impedance_mrayl"]
                z2 = MATERIALS[second]["impedance_mrayl"]
                reflection = abs((z2 - z1) / (z2 + z1))
                echo[i, j + 1] += weight * (0.25 * reflection)
    return gaussian_filter(echo, sigma=(0.65 / pitch, 0.18 / pitch))


def render(
    scene: Scene,
    probe: Probe,
    acquisition: Acquisition,
    seed: int = 42,
) -> SimulationResult:
    if probe.kind != "linear":
        raise ValueError("v0.2 supports linear probes only")
    if min(acquisition.pixel_mm, acquisition.width_mm, acquisition.depth_mm) <= 0:
        raise ValueError("FOV and pixel spacing must be positive")
    if not 0 < acquisition.dynamic_range_db <= 100:
        raise ValueError("dynamic_range_db must be in (0, 100]")
    if min(probe.center_frequency_mhz, probe.aperture_mm, probe.focus_depth_mm) <= 0:
        raise ValueError("Probe frequency, aperture and focus must be positive")

    nx = int(round(acquisition.width_mm / acquisition.pixel_mm))
    nz = int(round(acquisition.depth_mm / acquisition.pixel_mm))
    lateral_axis = (
        (np.arange(nx) - (nx - 1) / 2) * acquisition.pixel_mm
        + acquisition.lateral_center_z_mm
    )
    depth_axis = (np.arange(nz) + 0.5) * acquisition.pixel_mm
    lateral, depth = np.meshgrid(lateral_axis, depth_axis)

    labels = np.zeros((nz, nx), dtype=np.uint8)
    labels[(depth >= 0.55) & (depth < 1.25)] = 1
    labels[(depth >= 1.25) & (depth < 6.2)] = 2
    labels[(depth >= 6.2) & (depth < 10.0)] = 3
    if scene.mesh_section is None:
        for shape in scene.structures:
            mask = _ellipsoid_mask(shape, acquisition.plane_x_mm, lateral, depth)
            value = {"muscle": 3, "thyroid": 4, "nodule": 5, "background": 0}[shape.material]
            if value:
                labels[mask] = value
    else:
        mesh_masks = scene.mesh_section.masks
        expected_shape = labels.shape
        if any(mask.shape != expected_shape for mask in mesh_masks.values()):
            raise ValueError(
                f"Mesh section shape mismatch; expected {expected_shape}, "
                f"got { {key: mask.shape for key, mask in mesh_masks.items()} }"
            )
        labels[mesh_masks["thyroid"]] = 4
        labels[mesh_masks["nodule"]] = 5
        if "foci" in mesh_masks:
            labels[mesh_masks["foci"]] = 6

    # Short anisotropic coherence cells produce fine, resolved speckle rather than
    # the previous multi-millimetre lateral blur.
    scatter_depth = (
        scene.mesh_section.depth_surface_ras_y_mm - depth
        if scene.mesh_section is not None
        else depth
    )
    raw = _hash_complex_field(
        acquisition.plane_x_mm, lateral, scatter_depth, acquisition.pixel_mm, seed
    )
    frequency = probe.center_frequency_mhz
    sigma_lateral_mm = 0.15 + 0.010 * np.abs(depth_axis - probe.focus_depth_mm)
    sigma_lateral_px = np.clip(sigma_lateral_mm / acquisition.pixel_mm, 0.8, 4.5)
    sigma_axial_px = max(
        0.55,
        (1540.0 / (2.0 * frequency)) / 2.355 / 1000.0 / acquisition.pixel_mm,
    )
    field = np.empty_like(raw)
    for row, sigma in enumerate(sigma_lateral_px):
        real = gaussian_filter(raw[row].real, sigma=max(0.8, sigma), mode="reflect")
        imag = gaussian_filter(raw[row].imag, sigma=max(0.8, sigma), mode="reflect")
        field[row] = real + 1j * imag
    field = gaussian_filter(
        field.real, sigma=(sigma_axial_px, 0.0), mode="reflect"
    ) + 1j * gaussian_filter(
        field.imag, sigma=(sigma_axial_px, 0.0), mode="reflect"
    )
    field /= max(float(np.std(field.real) * np.sqrt(2.0)), 1e-5)

    amplitude = np.full(
        labels.shape, MATERIALS["background"]["scatter"], dtype=np.float32
    )
    for label, material in LABEL_MATERIAL.items():
        amplitude[labels == label] = MATERIALS[material]["scatter"]
    amplitude[labels == 6] = 1.05

    lobular = gaussian_filter(
        _hash_complex_field(
            acquisition.plane_x_mm + 0.37, lateral, scatter_depth, 1.2, seed + 19
        ).real,
        sigma=(7.0, 9.0),
    )
    amplitude *= np.clip(1.0 + 0.10 * lobular, 0.78, 1.22)
    muscle_fibers = np.exp(
        -(
            np.sin(
                (depth * 2.7 + lateral * 0.12) * np.pi + 0.45 * lobular
            )
            / 0.28
        )
        ** 2
    )
    amplitude[labels == 3] *= 0.82 + 0.24 * muscle_fibers[labels == 3]

    alpha = np.full(
        labels.shape,
        MATERIALS["background"]["attenuation_db_cm_mhz"],
        dtype=np.float32,
    )
    for label, material in LABEL_MATERIAL.items():
        alpha[labels == label] = MATERIALS[material]["attenuation_db_cm_mhz"]
    cumulative = np.cumsum(alpha, axis=0) * acquisition.pixel_mm / 10.0 * frequency
    attenuation = 10.0 ** (-cumulative / 10.0)
    envelope = np.abs(field) * amplitude * attenuation

    envelope += _interface_echo(labels, acquisition.pixel_mm) * 0.22
    envelope[labels == 6] += 0.30
    skin_line = np.exp(-0.5 * ((depth - 0.72) / 0.16) ** 2)
    superficial_fascia = np.exp(-0.5 * ((depth - 1.65) / 0.20) ** 2)
    fascia_1 = np.exp(
        -0.5 * ((depth - (2.7 + 0.38 * np.sin(lateral * 0.16))) / 0.17) ** 2
    )
    fascia_2 = np.exp(
        -0.5 * ((depth - (4.7 + 0.30 * np.sin(lateral * 0.13 + 1.3))) / 0.20) ** 2
    )
    envelope += (
        0.13 * skin_line
        + 0.045 * superficial_fascia
        + 0.025 * fascia_1
        + 0.018 * fascia_2
    )
    envelope += 0.035 * np.exp(-0.5 * ((depth - 7.35) / 0.22) ** 2)
    envelope += 0.015 * np.exp(-0.5 * ((depth - 12.45) / 0.24) ** 2)

    thyroid_mask = labels == 4
    for column in np.flatnonzero(thyroid_mask.any(axis=0)):
        posterior_row = np.flatnonzero(thyroid_mask[:, column])[-1]
        envelope[posterior_row, column] += 0.020
    thyroid_septa = np.exp(
        -0.5
        * (
            np.sin(lateral * 0.38 + depth * 0.31 + lobular * 0.7) / 0.12
        )
        ** 2
    )
    envelope += 0.009 * thyroid_septa * thyroid_mask

    nodule = labels == 5
    if nodule.any():
        nodule_boundary = nodule & (
            maximum_filter((~nodule).astype(np.uint8), size=3) > 0
        )
        envelope[nodule_boundary] += 0.009
        envelope[nodule] *= np.clip(
            0.90 + 0.12 * lobular[nodule], 0.72, 1.08
        )

    tgc = np.exp(np.clip((depth / 10.0) * 0.025, 0, 0.35))
    focal = 0.88 + 0.12 * np.exp(
        -0.5
        * ((depth - probe.focus_depth_mm) / max(4.0, probe.focus_depth_mm * 0.25))
        ** 2
    )
    envelope *= tgc * focal * 10.0 ** (acquisition.gain_db / 20.0)

    reference_amplitude = 0.50
    db = 20.0 * np.log10(np.maximum(envelope, 1e-6) / reference_amplitude)
    floor = -acquisition.dynamic_range_db
    bmode = np.clip((db - floor) / -floor * 255.0, 0, 255).astype(np.uint8)
    bmode[depth <= 0] = 0

    scene_record = {
        "case_id": scene.case_id,
        "source": scene.source,
        "structures": [asdict(structure) for structure in scene.structures],
        "mesh_source_hashes": scene.mesh_section.source_hashes if scene.mesh_section else None,
        "mesh_plane_ras_x_mm": scene.mesh_section.plane_ras_x_mm if scene.mesh_section else None,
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
        "backend_version": "0.3.0",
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
            "schema_version": 2,
            "case_id": scene.case_id,
            "source_asset": scene.source,
            "view": "right thyroid lobe longitudinal section",
            "plane": {
                "normal_axis": "RAS_X",
                "x_mm": scene.mesh_section.plane_ras_x_mm if scene.mesh_section else acquisition.plane_x_mm,
                "lateral_axis": "RAS_Z",
                "depth_axis": "negative_RAS_Y" if scene.mesh_section else "patient_Y",
            },
            "fov": {
                "width_mm": acquisition.width_mm,
                "depth_mm": acquisition.depth_mm,
            },
            "pixel_spacing_mm": acquisition.pixel_mm,
            "shape_depth_lateral": list(bmode.shape),
            "label_names": {str(key): value for key, value in LABEL_NAMES.items()},
            "seed": seed,
            "probe": asdict(probe),
            "acquisition": asdict(acquisition),
            "backend": "native_approximate",
            "backend_version": "0.2.6",
            "rf_available": False,
            "envelope_representation": "relative linear envelope before log compression",
            "clinical_validation": False,
            "config_sha256": config_hash,
            "scene_sha256": scene_hash,
            "scatter_field": "patient-coordinate hash lattice with anisotropic coherence kernel",
            "geometry_backend": "registered_mesh_section" if scene.mesh_section else "analytic_ellipsoid_fallback",
            "mesh_geometry": (
                {
                    "source_hashes": scene.mesh_section.source_hashes,
                    "plane_ras_x_mm": scene.mesh_section.plane_ras_x_mm,
                    "lateral_center_ras_z_mm": scene.mesh_section.lateral_center_ras_z_mm,
                    "depth_surface_ras_y_mm": scene.mesh_section.depth_surface_ras_y_mm,
                }
                if scene.mesh_section
                else None
            ),
            "visual_reference": {
                "title": "Thyroid ultrasound 110322134324 1347260.jpg",
                "author": "Nevit Dilmen",
                "url": "https://commons.wikimedia.org/wiki/File:Thyroid_ultrasound_110322134324_1347260.jpg",
                "license": "CC BY-SA 3.0",
                "use": "Qualitative visual target only; reference pixels are not used in rendering.",
            },
            "limitations": [
                "Educational image-formation approximation; not an RF channel or full-wave acoustic solver.",
                "Mesh-backed anatomy uses the governed CT-derived thyroid exterior and authored teaching nodule/foci; superficial tissue layers remain procedural.",
                "Effective material and display parameters are illustrative, not calibrated patient tissue measurements.",
                "No refraction, nonlinear propagation, harmonic imaging, Doppler or clinical validation.",
            ],
        },
    )
