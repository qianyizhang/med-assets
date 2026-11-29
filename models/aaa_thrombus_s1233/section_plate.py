"""Lay out matching clay views and direct sections from the AAA witness receipt."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKGROUND = "#17202a"
PANEL = "#222d39"
INK = "#eef3f6"
SOFT = "#b7c5ce"
COLORS = {"aaa-outer-wall": "#c78977", "aaa-lumen": "#91b3cd", "mural-thrombus": "#e6bd73"}


def loops(segments):
    """Close straight triangle-plane segments into their contour loops."""
    neighbors = {}
    for start, end in segments:
        a, b = tuple(start), tuple(end)
        if a == b:
            continue
        neighbors.setdefault(a, set()).add(b)
        neighbors.setdefault(b, set()).add(a)
    if any(len(linked) != 2 for linked in neighbors.values()):
        raise ValueError("Section includes a nonmanifold contour")
    contours = []
    while neighbors:
        start = min(neighbors)
        previous, point = start, min(neighbors[start])
        line = [start]
        while point != start:
            line.append(point)
            previous, point = point, next(p for p in neighbors[point] if p != previous)
        for point in line:
            del neighbors[point]
        contours.append(line)
    return contours


def label(draw, at, text, *, size=22, fill=INK):
    draw.text(at, text, fill=fill, font=ImageFont.load_default(size=size))


def sections(folder, receipt):
    image = Image.new("RGB", (1200, 680), BACKGROUND)
    draw = ImageDraw.Draw(image)
    label(draw, (39, 26), "Aneurysm sac and residual lumen", size=34)
    label(
        draw, (40, 73), "Exact sections through the s1233-based authored teaching meshes", fill=SOFT
    )
    cards = [(40, 115, 558, 565), (575, 115, 1160, 565)]
    for index, (name, section) in enumerate(receipt["sections"].items()):
        x0, y0, x1, y1 = cards[index]
        draw.rounded_rectangle(cards[index], 13, fill=PANEL)
        label(draw, (x0 + 20, y0 + 15), name.capitalize(), size=25)
        label(
            draw,
            (x0 + 20, y0 + 49),
            "Maximum sac region" if index == 0 else "Oblique plane through both necks",
            fill=SOFT,
        )
        contour = section["parts"]
        donor = contour["normal-donor"]
        wall = contour["aaa-outer-wall"]
        across = [point[0] for seg in wall for point in seg]
        up = [point[1] for seg in wall for point in seg]
        center_x, center_y = (max(across) + min(across)) / 2, (max(up) + min(up)) / 2
        scale = 6.0 if index == 0 else 2.90
        left, top = (x1 + x0) / 2, (y1 + y0) / 2 + 20
        if index == 0:

            def project(p, x=left, y=top, cx=center_x, cy=center_y, factor=scale):
                return (x + factor * (p[0] - cx), y - factor * (p[1] - cy))
        else:

            def project(p, x=left, y=top, cx=center_x, cy=center_y, factor=scale):
                return (x - factor * (p[0] - cx), y - factor * (p[1] - cy))

        for key, color in COLORS.items():
            projected = [[project(point) for point in poly] for poly in loops(contour[key])]
            # The outer wall's transverse inner loop is covered by its two exact contents.
            for poly in projected:
                draw.polygon(poly, fill=color)
        for a, b in donor:
            if index == 0 or (min(up) <= a[1] <= max(up) and min(up) <= b[1] <= max(up)):
                draw.line([project(a), project(b)], fill="#e9edf1", width=2)
        if index == 0:
            label(draw, (left - 32, y0 + 88), "Anterior", size=17, fill=SOFT)
            label(draw, (left - 35, y1 - 34), "Posterior", size=17, fill=SOFT)
        else:
            label(draw, (x0 + 20, y1 - 33), "Anterior", size=17, fill=SOFT)
            label(draw, (x1 - 98, y1 - 33), "Posterior", size=17, fill=SOFT)
    labels = [
        ("Aneurysm wall", COLORS["aaa-outer-wall"]),
        ("Patent lumen", COLORS["aaa-lumen"]),
        ("Mural thrombus", COLORS["mural-thrombus"]),
        ("Normal CT contour", "#e9edf1"),
    ]
    for i, (name, color) in enumerate(labels):
        dx = 40 + i * 282
        draw.rounded_rectangle((dx, 599, dx + 18, 616), 4, fill=color)
        label(draw, (dx + 27, 593), name, size=20)
    label(
        draw,
        (40, 639),
        "Colors identify materials. Sections depict the authored geometry for orientation.",
        size=18,
        fill=SOFT,
    )
    image.save(folder / "section.webp", quality=92)


def clay(folder):
    canvas = Image.new("RGB", (1200, 670), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    label(draw, (40, 25), "Normal aortic contour and authored fusiform sac", size=33)
    label(draw, (40, 68), "Matched orthographic scale and neutral clay lighting", fill=SOFT)
    for i, view in enumerate(("anterior", "lateral-oblique")):
        for j, variant in enumerate(("normal", "sac")):
            offset = 40 + (i * 2 + j) * 283
            image = Image.open(folder / f"{variant}-clay-{view}.png").convert("RGB")
            # Maintain identical scale and crop in each of the four clay views.
            crop = image.crop((136, 5, 514, 645))
            tile = crop.resize((274, 464), Image.Resampling.LANCZOS)
            canvas.paste(tile, (offset, 126))
            label(draw, (offset + 12, 608), "Normal base" if j == 0 else "Authored sac", size=19)
        label(
            draw,
            (52 + i * 566, 99),
            "Anterior" if i == 0 else "Lateral oblique",
            size=18,
            fill=SOFT,
        )
    canvas.save(folder / "neutral-clay.webp", quality=91)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    evidence = json.loads((args.folder / "witness.json").read_text())
    sections(args.folder, evidence)
    clay(args.folder)


if __name__ == "__main__":
    main()
