"""Draw matched transverse sections of the exact carotid exports for review."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rebuild import HERE, PARTS, REPO, SPACING, contours, decode, sha

from assetkit.recipe_inputs import load_recipe_asset

PAPER = "#17212a"
INK = "#e8e9e9"
SECONDARY = "#a2b3c1"
COLORS = ("#975e52", "#78bbd5", "#f0c781")


def draw(drawer, point, text, size, color=INK, anchor="la"):
    drawer.text(point, text, font=ImageFont.load_default(size=size), fill=color, anchor=anchor)


def project(ring, center):
    return [tuple(row) for row in center - 21 * (ring - np.array((143.2, 120.0)))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    record = load_recipe_asset(HERE / "asset.record.json")
    exports = record["revisions"][0]["exports"]
    meshes = {}
    for export in exports:
        path = REPO / export["path"]
        if sha(path) != export["sha256"]:
            raise ValueError(f"The packed witness input changed: {path}")
        meshes[export["id"]] = decode(path)
    source = record["sources"][0]
    donor = REPO / source["path"]
    if sha(donor) != source["sha256"]:
        raise ValueError("The donor witness input changed")
    image = Image.new("RGB", (1260, 612), PAPER)
    canvas = ImageDraw.Draw(image)
    draw(canvas, (36, 27), "Right carotid | transverse sections", 34)
    draw(
        canvas,
        (36, 78),
        "Matched scale. Transverse planes through the exact teaching exports.",
        18,
        SECONDARY,
    )
    panels = [
        (382.0, "Common carotid", "s1127 donor and retained trunk"),
        (400.9, "Internal carotid bulb", "Eccentric plaque and residual channel"),
        (406.4, "Distal to the plaque", "Separate internal and external branches"),
    ]
    for i, (level, title, subtitle) in enumerate(panels):
        ox = 36 + i * 400
        canvas.rounded_rectangle((ox, 122, ox + 382, 519), radius=15, fill="#101a23")
        draw(canvas, (ox + 18, 140), title, 23)
        draw(canvas, (ox + 18, 173), subtitle, 15, SECONDARY)
        draw(canvas, (ox + 191, 208), "A", 14, SECONDARY, anchor="ma")
        draw(canvas, (ox + 29, 346), "R", 14, SECONDARY, anchor="mm")
        center = np.array((ox + 191, 345))

        for part, color in zip(PARTS, COLORS, strict=True):
            for ring in contours(*meshes[part], level):
                poly = project(ring, center)
                canvas.polygon(poly, fill=color)
                canvas.line([*poly, poly[0]], fill=color, width=2)
        if i == 0:
            (ring,) = contours(*decode(donor), level)
            poly = project(ring, center)
            canvas.line([*poly, poly[0]], fill="#e0d8cc", width=2)
        else:
            rings = sorted(contours(*meshes[PARTS[0]], level), key=lambda ring: -ring[:, 0].mean())
            for label, ring in zip(("ICA", "ECA"), rings, strict=True):
                pixels = project(ring, center)
                x, y = np.mean(pixels, axis=0)
                top = min(point[1] for point in pixels)
                draw(canvas, (x, min(top - 18, y - 38)), label, 15, anchor="mb")
        draw(canvas, (ox + 191, 497), f"Voxel z = {level:.1f}", 14, SECONDARY, anchor="ms")
    x = 36
    for color, label in zip(
        (*COLORS, "#e0d8cc"), ("Exterior envelope", "Lumen", "Plaque", "Donor outline"), strict=True
    ):
        canvas.rounded_rectangle((x, 541, x + 18, 559), radius=4, fill=color)
        draw(canvas, (x + 26, 538), label, 16)
        x += 180
    scale_px = 21 / SPACING * 5
    canvas.line(((1090, 549), (1090 + scale_px, 549)), fill=INK, width=3)
    draw(canvas, (1090 + scale_px / 2, 570), "5 mm", 14, SECONDARY, anchor="ma")
    draw(
        canvas,
        (36, 577),
        "Illustrative pathology and lumen. Geometry for orientation.",
        15,
        SECONDARY,
    )
    target = args.output / "carotid-sections.png"
    image.save(target)
    evidence = dict(
        image=target.name,
        sha256=sha(target),
        zVoxels=[row[0] for row in panels],
        donorSha256=source["sha256"],
        meshSha256={row["id"]: row["sha256"] for row in exports},
    )
    (args.output / "sections.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
