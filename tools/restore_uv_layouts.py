"""Replay original UV diagrams from frozen polygon loops in headless Blender."""

import argparse
import io
import json
import sys
import zlib
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]


def original_png(image):
    """Keep Pillow's row filters but use the original zlib settings even on zlib-ng wheels."""
    from PIL.PngImagePlugin import putchunk

    encoded = io.BytesIO()
    image.save(encoded, "PNG")
    raw = encoded.getvalue()
    # RGB output contains only IHDR, IDAT chunks and IEND.
    output = io.BytesIO()
    output.write(raw[:33])
    offset = 33
    compressed = bytearray()
    while raw[offset + 4 : offset + 8] == b"IDAT":
        length = int.from_bytes(raw[offset : offset + 4], "big")
        compressed.extend(raw[offset + 8 : offset + 8 + length])
        offset += length + 12
    encoder = zlib.compressobj(6, memLevel=9, strategy=zlib.Z_FILTERED)
    data = encoder.compress(zlib.decompress(compressed)) + encoder.flush()
    for start in range(0, len(data), 65536):
        putchunk(output, b"IDAT", data[start : start + 65536])
    putchunk(output, b"IEND", b"")
    return output.getvalue()


def layout(meshes, cardiac):
    from PIL import Image, ImageDraw

    if cardiac:
        size, layer, background, ink = 2048, "Baked tissue atlas", (18, 24, 32), (74, 156, 169)
    else:
        size, layer, background, ink = 1024, "Teaching UV", (13, 25, 35), (75, 163, 183)
    image = Image.new("RGB", (size, size), background)
    draw = ImageDraw.Draw(image)
    for mesh in meshes:
        uv = mesh.uv_layers[layer].data
        for face in mesh.polygons:
            points = [
                (uv[i].uv.x * (size - 1), (1 - uv[i].uv.y) * (size - 1)) for i in face.loop_indices
            ]
            draw.line(points + points[:1], fill=ink)
    return original_png(image)


def main():
    sys.path.insert(0, str(ROOT / "src"))
    from med_assets.artifacts import install_verified_bytes, repo_file, verify_bytes, verify_payload

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", choices=("workshop", "cardiac"))
    parser.add_argument(
        "pillow", type=Path, help="Directory containing the Blender Python Pillow wheel"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    sys.path.insert(0, str(args.pillow.resolve()))
    pins = {
        name: digest
        for digest, name in (
            line.split("  ", 1)
            for line in (ROOT / "sources/imports/SHA256SUMS").read_text().splitlines()
        )
    }
    cardiac = args.package == "cardiac"
    if cardiac:
        name = "heart/Cardiac_Atlas/Cardiac_Atlas.blend"
        source = repo_file(ROOT, name, exists=False)
        if not source.exists():
            parser.error("Restore imported-blender-sources-03 first")
        claim = dict(path=name, sha256=pins[name], bytes=source.stat().st_size)
    else:
        claim = json.loads((ROOT / "body/anatomy-workshop-r1/recipes/compact.json").read_text())[
            "output"
        ]
        source = repo_file(ROOT, claim["path"])
    verify_payload(source, claim)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    prefix = (source.parent.relative_to(ROOT) / "textures").as_posix() + "/"
    layouts = [name for name in pins if name.startswith(prefix) and "_UV_" in name]
    if len(layouts) != (1 if cardiac else 17):
        raise ValueError("Incomplete original UV layout inventory")
    pending = []
    for name in layouts:
        if cardiac:
            meshes = [
                bpy.data.objects[f"{side} | complete wall"].data
                for side in ("LV", "RV", "LA", "RA")
            ]
        else:
            organ = Path(name).name.split("_UV_")[0]
            meshes = [
                obj.data
                for obj in bpy.data.objects
                if obj.type == "MESH" and obj.get("organ_id") == organ
            ]
        data = layout(meshes, cardiac)
        pin = dict(path=name, sha256=pins[name], bytes=len(data))
        verify_bytes(data, pin)
        path = repo_file(ROOT, name, exists=False)
        if path.exists():
            verify_payload(path, pin)
        else:
            pending.append((data, path, pin))
    count = sum(install_verified_bytes(*item) for item in pending)
    print(f"{args.package}: verified {len(layouts)} original UV layouts, restored {count}")


if __name__ == "__main__":
    main()
