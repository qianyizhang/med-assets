"""Lay out the exact AV valve section contours from the Blender witness."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

COLORS = {
    "annulus": "#a0b1cd",
    "anterior": "#71b6e0",
    "posterior": "#edb563",
    "septal": "#98d69d",
}


def face(size, bold=False):
    system = Path("/System/Library/Fonts/Supplemental")
    path = system / ("Arial Bold.ttf" if bold else "Arial.ttf")
    return (
        ImageFont.truetype(str(path), size) if path.is_file() else ImageFont.load_default(size=size)
    )


def shell_background():
    image = Image.new("RGB", (1200, 630), "#172027")
    return image, ImageDraw.Draw(image)


def section_plate(out, data):
    image, draw = shell_background()
    draw.text(
        (49, 30), "Atrioventricular leaflets at the annulus", font=face(33, True), fill="#f1f3f4"
    )
    draw.text(
        (50, 76),
        "Coronal cuts through the exact packed teaching meshes",
        font=face(23),
        fill="#c3d1db",
    )
    scale = 14
    for index, (valve, cut) in enumerate(data.items()):
        x0 = 46 + index * 565
        x1 = x0 + 542
        draw.rounded_rectangle((x0, 127, x1, 489), radius=14, fill="#24313a")
        draw.text((x0 + 23, 146), valve.title() + " valve", font=face(24, True), fill="#f0f3f6")
        draw.text((x0 + 23, 185), "Atrial side", font=face(19), fill="#b7c4cf")
        draw.text((x0 + 23, 454), "Ventricular side", font=face(19), fill="#b7c4cf")
        segments = cut["contours"]
        rendered = [p for part in segments.values() for seg in part for p in seg]
        x_middle = (min(v[0] for v in rendered) + max(v[0] for v in rendered)) / 2
        z_middle = (min(v[1] for v in rendered) + max(v[1] for v in rendered)) / 2
        for name, part in segments.items():
            color = next(value for key, value in COLORS.items() if key in name)
            for segment in part:
                draw.line(
                    [
                        (x0 + 273 + (x - x_middle) * scale, 326 - (z - z_middle) * scale)
                        for x, z in segment
                    ],
                    fill=color,
                    width=3,
                )
        draw.text(
            (x1 - 153, 431),
            "R →",
            font=face(18, True),
            fill="#b7c4cf",
        )
    x = 50
    for key, color in COLORS.items():
        draw.rounded_rectangle((x, 523, x + 20, 543), radius=4, fill=color)
        draw.text((x + 31, 518), key.title(), font=face(23), fill="#e6edf1")
        x += 203
    x = 991
    draw.line((x, 531, x + 5 * scale, 531), fill="#b3c3ce", width=3)
    draw.text((x - 11, 547), "5 model mm", font=face(17), fill="#b7c4cf")
    draw.text(
        (51, 581),
        "A single cut samples two tricuspid leaflets. Use the atrial view to see all three.",
        fill="#c3d1db",
        font=face(20),
    )
    image.save(out / "sections.webp", quality=92)


def matched_plate(out, valve):
    image, draw = shell_background()
    heading = valve.title() + " valve from the atrial side"
    draw.text((48, 27), heading, font=face(33, True), fill="#f1f3f4")
    draw.text(
        (49, 76),
        "Matched atlas frame, view scale and neutral clay lighting",
        font=face(22),
        fill="#c3d1db",
    )
    for x, key, title in [
        (45, "atlas", "Governed atlas"),
        (613, "teaching", "Selectable teaching geometry"),
    ]:
        with Image.open(out / f"{valve}-atrial-{key}.png") as original:
            view = original.resize((542, 416), Image.Resampling.LANCZOS).convert("RGB")
            image.paste(view, (x, 124))
        draw.text((x + 16, 559), title, font=face(23), fill="#ebeff1")
    image.save(out / f"{valve}-matched-clay.webp", quality=92)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    args = parser.parse_args()
    path = args.workspace
    receipt = json.loads((path / "witness.json").read_text())
    for render in receipt["renders"]:
        if sha256((path / render["file"]).read_bytes()).hexdigest() != render["sha256"]:
            raise ValueError(f"Rendered witness does not match the receipt: {render['file']}")
    for valve in ("mitral", "tricuspid"):
        matched_plate(path, valve)
    section_plate(path, receipt["sections"])
    plates = ("mitral-matched-clay.webp", "tricuspid-matched-clay.webp", "sections.webp")
    (path / "plates.json").write_text(
        json.dumps(
            {name: sha256((path / name).read_bytes()).hexdigest() for name in plates},
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
