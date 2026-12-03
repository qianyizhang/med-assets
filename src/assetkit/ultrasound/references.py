"""Collect verified image references declared by the study."""

import json
import re
from hashlib import sha256
from pathlib import Path

from med_assets.ultrasound.sweep import validate_image


def reference_sources(research: Path, regional_sources):
    refs = json.loads((research / "gallbladder.json").read_text())
    files = {}
    landmarks = set()
    sources = [
        "hepatopancreatic.json",
        "renal-splenic.json",
        "great-vessels.json",
        "normal-landmarks.json",
    ]
    sources.extend(regional_sources)
    for source in sources:
        group = json.loads((research / source).read_text())
        if source == "normal-landmarks.json":
            landmarks.update(group)
        for key, ref in group.items():
            if ref.get("role") in ("related", "comparison-and-related"):
                landmarks.add(key)
            if key in refs:
                raise ValueError(f"Duplicate reference {key}")
            name = Path(ref["path"]).name
            if ref["path"] != "references/" + name or not re.fullmatch(
                r"[a-z0-9][a-z0-9-]*\.webp", name
            ):
                raise ValueError(f"Invalid reference path {key}")
            if ref["path"] in files:
                raise ValueError(f"Duplicate reference output: {ref['path']}")
            path = research / "acquired" / name
            if sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
                raise ValueError(f"Unexpected acquired image identity: {name}")
            validate_image(path)
            files[ref["path"]] = path
            refs[key] = ref
    return refs, files, landmarks
