"""Verify local regional payloads."""

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

from med_assets.artifacts import repo_file, source_path, unique_keys, verify_bytes, verify_payload
from med_assets.contracts import validate
from med_assets.contracts.generated import (
    LegacyVolumetricRegion,
    VolumetricClaim,
    VolumetricDocument,
    VolumetricPreset,
    VolumetricRegion,
)
from med_assets.ultrasound.receipt import check_region_selection, check_scan_geometry


def keyed[T: Mapping[str, Any]](rows: Sequence[T]) -> dict[str, T]:
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate regional volume identifier")
    return result


class RegionalBundle:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve(strict=True)
        raw = repo_file(self.root, "manifest.json").read_bytes()
        data = json.loads(raw, object_pairs_hook=unique_keys)
        validate(
            "LegacyVolumetricManifest"
            if isinstance(data, dict) and data.get("schemaVersion") == 1
            else "VolumetricManifest",
            data,
        )
        self.manifest = cast(VolumetricDocument, data)
        self.digest = hashlib.sha256(raw).hexdigest()
        self.regions: dict[str, VolumetricRegion | LegacyVolumetricRegion] = keyed(
            self.manifest["regions"]
        )
        self.presets: dict[str, VolumetricPreset] = keyed(self.manifest["presets"])
        self.claims: dict[str, VolumetricClaim] = {}
        for region in self.regions.values():
            self.check_region(region)
        for preset in [*self.presets.values(), *self.manifest.get("exploratory", [])]:
            self.check_preset(preset)
        if self.manifest["schemaVersion"] == 2:
            stations = keyed([*self.manifest["presets"], *self.manifest.get("exploratory", [])])
            for region in self.manifest["regions"]:
                self.check_paths(region, stations)
        for name, claim in self.claims.items():
            verify_payload(repo_file(self.root, name), dict(claim, path=name))

    @staticmethod
    def check_paths(region: VolumetricRegion, presets: dict[str, VolumetricPreset]) -> None:
        up, front = (region["orientation"][k] for k in ("up", "front"))
        if (
            abs(math.hypot(*up) - 1) > 1e-5
            or abs(math.hypot(*front) - 1) > 1e-5
            or abs(math.sumprod(up, front)) > 1e-5
        ):
            raise ValueError(f"Invalid patient orientation: {region['id']}")
        paths = keyed(region["sweeps"])
        expected = {key for key, p in presets.items() if p["regionId"] == region["id"]}
        if paths.keys() != expected:
            raise ValueError(f"Incomplete or misplaced probe sweeps: {region['id']}")
        for name, path in paths.items():
            steps, target = path["steps"], path["target"]
            if type(target) is not int or target >= len(steps):
                raise ValueError(f"Invalid sweep target: {name}")
            preset = presets[name]
            pose = preset["pose"]
            if path["kind"] != "registered":
                anchor = steps[target]
                if (
                    target in (0, len(steps) - 1)
                    or path["console"] != preset["console"]
                    or anchor["windowMm"] != preset["windowMm"]
                    or anchor.get("seatingMm") != pose.get("seatingMm")
                    or any(anchor[k] != pose[k] for k in ("beam", "width", "contact"))
                ):
                    raise ValueError(f"Missing saved pose in sweep: {name}")
            for index, step in enumerate(steps):
                check_scan_geometry({**pose, **step}, step["windowMm"])
                if any(
                    x < o or x > o + (n - 1) * d
                    for x, o, n, d in zip(
                        step["contact"],
                        region["origin"],
                        region["dims"],
                        region["spacing"],
                        strict=True,
                    )
                ):
                    raise ValueError(f"Probe outside regional grid: {name}")
                if not index:
                    continue
                last = steps[index - 1]
                if (
                    math.dist(last["contact"], step["contact"]) > 4
                    or any(math.dist(last[k], step[k]) > 0.2 for k in ("width", "beam"))
                    or all(last[k] == step[k] for k in ("contact", "width", "beam"))
                ):
                    raise ValueError(f"Discontinuous or static probe sweep: {name}")

    def check_region(self, region: VolumetricRegion | LegacyVolumetricRegion) -> None:
        payloads = region["payloads"]
        extensions = (".usvol.bin", ".usvol.json", ".patch.bin", ".patch.json", ".mesh", ".png")
        if self.manifest.get("fidelity") == 3:
            extensions += (".detail.bin",)
        for name, claim in payloads.items():
            source_path(name)
            if not name.endswith(extensions):
                raise ValueError(f"Unsupported regional volume file: {name}")
            if name in self.claims:
                raise ValueError(f"Duplicate regional volume file: {name}")
            self.claims[name] = claim

        if not region["skinMeshes"] or min(region["spacing"]) <= 0 or region["cameraDistance"] <= 0:
            raise ValueError(f"Invalid regional grid or skin: {region['id']}")
        patches = keyed(region["patches"])
        variants = keyed(region["variants"])
        volumes = {region["volumeStem"]: math.prod(region["dims"])}
        volumes.update({row["volumeStem"]: math.prod(region["dims"]) for row in variants.values()})
        volumes.update({row["stem"]: 48**3 for row in patches.values()})
        declared = set(region["skinMeshes"])
        details = region.get("details", [])
        if details and self.manifest.get("fidelity") != 3:
            raise ValueError("Only a fidelity study may mount anatomy patches")
        materials: set[int] = set()
        for field in keyed(details).values():
            path = field["path"]
            if (
                not path.endswith(".detail.bin")
                or path in declared
                or min(field["spacing"]) <= 0
                or math.prod(field["dims"]) > 128 * 1024**2
            ):
                raise ValueError("Invalid anatomical detail field")
            declared.add(path)
            axes = field["axes"]
            for i, axis in enumerate(axes):
                for j, other in enumerate(axes):
                    if abs(math.sumprod(axis, other) - int(i == j)) > 1e-5:
                        raise ValueError("Invalid anatomical detail frame")
            for tissue in field["tissues"]:
                label = tissue["id"]
                if label in materials or not 37 <= label <= 255:
                    raise ValueError("Conflicting acoustic material")
                materials.add(label)
        meshes = list(region["displayMeshes"])
        for variant in variants.values():
            meshes.extend(variant["displayMeshes"])
            declared.update(variant.get("skinMeshes", []))
        for mesh in meshes:
            if mesh.get("patchId") and mesh["patchId"] not in patches:
                raise ValueError("Display mesh binds an unknown patch")
            declared.add(mesh["path"])
        for stem, count in volumes.items():
            required = [stem + ".bin", stem + ".json"]
            if not set(required) <= payloads.keys() or payloads[required[0]]["bytes"] != 4 * count:
                raise ValueError(f"Invalid regional volume binding: {stem}")
            declared.update(required)
        if declared - payloads.keys() or any(
            not name.endswith(".png") for name in payloads.keys() - declared
        ):
            raise ValueError(f"Invalid regional payload inventory: {region['id']}")

    def check_preset(self, preset: VolumetricPreset) -> None:
        region = self.regions.get(preset["regionId"])
        if not region:
            raise ValueError(f"Unknown preset region: {preset['id']}")
        self.check_settings(region, preset)
        if (preset.get("reviewOpening") or preset.get("interruptedReceiver")) and self.manifest.get(
            "fidelity"
        ) != 3:
            raise ValueError("Unexpected fidelity preset")
        for image in [preset.get("capture"), preset.get("prior"), preset.get("reviewOpening")]:
            if image and region["payloads"].get(image["path"], {}).get("sha256") != image["sha256"]:
                raise ValueError(f"Unpinned preset image: {preset['id']}")

    @staticmethod
    def check_settings(region: VolumetricRegion | LegacyVolumetricRegion, settings) -> None:
        check_scan_geometry(settings["pose"], settings["windowMm"])
        check_region_selection(region, settings)

    def read(self, name: str) -> bytes:
        claim = self.claims[source_path(name)]
        raw = repo_file(self.root, name).read_bytes()
        return verify_bytes(raw, dict(claim, path=name))
