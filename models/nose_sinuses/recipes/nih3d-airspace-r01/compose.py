"""Encode the two reviewed views as lossless WebPs."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--renders", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
rows = json.loads((args.renders / "bindings.json").read_bytes())
views = {"candidate-plusY.png", "candidate-oblique.png"}
if len(rows) != len(views) or {row["file"] for row in rows} != views:
    raise ValueError("Expected both retained views of the nasal cast")
for row in rows:
    if hashlib.sha256((args.renders / row["file"]).read_bytes()).hexdigest() != row["png_sha256"]:
        raise ValueError("Render hash mismatch")

args.out.mkdir(parents=True)
bindings = []
for row in rows:
    target = args.out / Path(row["file"]).with_suffix(".webp")
    with Image.open(args.renders / row["file"]) as source:
        source.save(target, lossless=True)
        with Image.open(target) as result:
            if (
                result.size != source.size
                or result.convert("RGBA").tobytes() != source.convert("RGBA").tobytes()
            ):
                raise ValueError(f"WebP pixels differ for {target.name}")
    bindings.append(
        dict(
            file=target.name,
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            decoded_pixels_exact_to_png_sha256=row["png_sha256"],
        )
    )
(args.out / "media-bindings.json").write_text(json.dumps({"native": bindings}, indent=2) + "\n")
