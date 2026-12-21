"""One definition of the payloads that identify a regional acquisition."""

import math
from collections.abc import Mapping
from typing import Any


def anatomy_pins(region: Mapping[str, Any], settings: Mapping[str, Any]) -> dict[str, str]:
    def select(items: str, key: str) -> dict[str, Any]:
        matches = [item for item in region[items] if item["id"] == settings[key]]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous {key}")
        return matches[0]

    volume = select("variants", "variantId") if settings.get("variantId") else region
    stems = [volume["volumeStem"]]
    if settings.get("patchId"):
        stems.append(select("patches", "patchId")["stem"])
    names = [stem + suffix for stem in stems for suffix in (".bin", ".json")]
    names.extend(volume.get("skinMeshes", region["skinMeshes"]))
    return {name: region["payloads"][name]["sha256"] for name in names}


def check_scan_geometry(pose: Mapping[str, Any], window: list[float]) -> None:
    if min(pose["fieldWidthMm"], pose["fieldDepthMm"], *window[::2]) <= 0:
        raise ValueError("The physical scan field must be positive")
    width, beam = pose["width"], pose["beam"]
    if (
        abs(math.hypot(*beam) - 1) > 0.002
        or abs(math.hypot(*width) - 1) > 0.002
        or abs(sum(a * b for a, b in zip(width, beam, strict=True))) > 0.002
    ):
        raise ValueError("The probe requires orthonormal beam and width axes")


def check_region_selection(region: Mapping[str, Any], settings: Mapping[str, Any]) -> None:
    for key, items in (("patchId", "patches"), ("variantId", "variants")):
        if key in settings and sum(row["id"] == settings[key] for row in region[items]) != 1:
            raise ValueError(f"Unknown regional {key}")
