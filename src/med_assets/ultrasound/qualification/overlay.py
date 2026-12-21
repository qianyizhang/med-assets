"""Check authored target geometry against the original material palette."""

import re
from typing import Any
from xml.etree import ElementTree

from .ledger import digest

SVG = "{http://www.w3.org/2000/svg}"
# Stamped targets use the fixed v1 display colors regardless of the mounted
# acoustic field. Neck labels intentionally use Muscle and Thyroid nodule.
PALETTE = {
    "Muscle": "#b36d65",
    "Thyroid nodule": "#b9adce",
    "Air": "#101b2b",
    "Background soft tissue": "#727981",
    "Subcutaneous fat": "#cfb882",
    "Gallbladder wall": "#99b881",
    "Bile": "#5c9f89",
    "Vessel lumen": "#5687af",
    "Vessel wall": "#91b6d6",
    "Right kidney": "#a38ba9",
    "Calculus": "#f4ebac",
    "Thyroid": "#c18591",
    "Node cortex": "#b796a9",
    "Context": "#a98b7e",
    "Plaque": "#eed2a9",
    "Dilated collecting system": "#75b5d4",
    "shadow": "#243140",
    "unassessable": "#424956",
}
BANNER_END = round(102 / 1126 * 100, 3)


def rubric_digest(view: dict[str, Any]) -> str:
    keys = ("archetype", "purpose", "ask", "landmarks", "mustExclude", "rubric")
    return digest({key: view[key] for key in keys})


def check_overlay(svg: bytes, landmarks: list[str]) -> None:
    """Accept only closed, normalized regions with no executable or external content."""
    root = ElementTree.fromstring(svg)
    if root.tag != SVG + "svg" or root.attrib != {
        "width": "1536",
        "height": "1126",
        "viewBox": "0 0 100 100",
        "preserveAspectRatio": "none",
    }:
        raise ValueError("Expected normalized overlay on the stamped canvas")
    seen = set()
    for group in root:
        if (
            group.tag != SVG + "g"
            or set(group.attrib) != {"data-landmark", "data-tissue"}
            or group.get("data-tissue") not in PALETTE
            or not len(group)
        ):
            raise ValueError("Expected labeled tissue group")
        seen.add(group.attrib["data-landmark"])
        for path in group:
            if (
                path.tag != SVG + "path"
                or len(path)
                or set(path.attrib) != {"d", "fill"}
                or path.attrib["fill"] != PALETTE[group.attrib["data-tissue"]]
            ):
                raise ValueError("Expected a filled path")
            commands = path.attrib["d"].split()
            if len(commands) < 8 or commands[0] != "M" or commands[-1] != "Z":
                raise ValueError("Expected a closed region")
            i = 0
            while i < len(commands) - 1:
                count = {"M": 2, "L": 2, "Q": 4, "C": 6}.get(commands[i])
                if not count or (i and commands[i] == "M") or i + count >= len(commands) - 1:
                    raise ValueError("Invalid overlay geometry")
                for axis, coordinate in enumerate(commands[i + 1 : i + 1 + count]):
                    if (
                        not re.fullmatch(r"\d+(?:\.\d+)?", coordinate)
                        or not (BANNER_END if axis % 2 else 0) <= float(coordinate) <= 100
                    ):
                        raise ValueError("Overlay coordinate out of bounds")
                i += count + 1
    if seen != set(landmarks):
        raise ValueError("Overlay landmarks differ from the authored view")
