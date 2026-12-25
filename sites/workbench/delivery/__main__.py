"""Build a private rehearsal or a selected Guides candidate locally."""

import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
from importlib import import_module
from pathlib import Path

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.viewer import VIEWER, viewer_lock

from ..guides.__main__ import mount
from ..regional_player import REPO, Player, viewer_files
from .candidate import field_metadata, pinned_inputs, prepare
from .packs import Member, PackWriter, canonical, digest

# Retain the prior player's model credits at the portable viewer's existing notices URL.
MODEL_NOTICES = (
    "body/anatomy-workshop-r1/docs/licenses/NOTICE.md",
    "body/anatomy-workshop-r1/docs/licenses/TotalSegmentator-v2.0.1-LICENSE.txt",
    "body/anatomy-workshop-r1/docs/licenses/CC-BY-4.0.txt",
    "models/skin/exports/bp3d-envelope-r01/ATTRIBUTION.md",
    "models/breasts_hra/exports/source-candidate-02/ATTRIBUTION.md",
    "models/lymph_node/ATTRIBUTION.md",
    "models/placenta/ATTRIBUTION.md",
    "experiments/ultrasound-sweep/cardiac/CC-BY-SA-3.0.txt",
)


def model_notices() -> bytes:
    return b"\n\n".join(
        name.encode() + b"\n\n" + repo_file(REPO, name).read_bytes() for name in MODEL_NOTICES
    )


def scan_packs(writer: PackWriter, app: Player, candidate: bool) -> None:
    volume = app.volume
    if volume is None:
        raise ValueError("Expected a mounted regional volume")

    def asset(path: str) -> Member:
        name = "volumetric/" + path
        raw = volume.read(path)
        if candidate and path.endswith(".json"):
            raw = field_metadata(raw)
        return Member(name, raw, "mesh" if path.endswith(".mesh") else "deflate")

    for region in volume.regions.values():
        stem = region["volumeStem"]
        base = Member("volumetric/" + stem + ".bin", volume.read(stem + ".bin"), "planar")
        shared = {stem + ".json", *region["skinMeshes"]}
        shared.update(m["path"] for m in region["displayMeshes"])
        shared.update(d["path"] for d in region.get("details", []))
        for patch in region["patches"]:
            shared.update(patch["stem"] + ext for ext in (".json", ".bin"))
        # Meshes shared by variants must not depend on which variant was loaded first.
        variants = region["variants"]
        extra = set()
        for variant in variants:
            extra.update(m["path"] for m in variant["displayMeshes"])
            extra.update(variant.get("skinMeshes", []))
        writer.add_pack([base, *map(asset, shared)])
        if extra - shared:
            writer.add_pack(map(asset, extra - shared))
        for variant in variants:
            stem = variant["volumeStem"]
            delta = Member("volumetric/" + stem + ".bin", volume.read(stem + ".bin"), "xor", base)
            writer.add_pack([delta, asset(stem + ".json")])


def illustration_webp(raw: bytes) -> bytes:
    """Optional local display experiment. Preserve dimensions, banner and clinical originals."""
    try:
        image = import_module("PIL.Image")
        features = import_module("PIL.features")
    except ImportError as e:
        raise ValueError("Use uv run --with Pillow==12.2.0 for illustration WebPs") from e
    if image.__version__ != "12.2.0" or features.version("webp") != "1.6.0":
        raise ValueError("Expected Pillow 12.2.0 and libwebp 1.6.0")
    with image.open(io.BytesIO(raw)) as source:
        out = io.BytesIO()
        source.save(out, "WEBP", quality=88, method=6)
        with image.open(io.BytesIO(out.getvalue())) as decoded:
            decoded.load()
            if decoded.size != source.size:
                raise ValueError("Changed illustration dimensions")
        return out.getvalue()


def assemble(
    app: Player,
    output: Path,
    *,
    previous: Path | None = None,
    webp: bool = False,
    lock: dict | None = None,
) -> dict:
    """Materialize only the selected Guides routes from a verified mount."""
    writer = PackWriter(output / "packs", previous)
    scan_packs(writer, app, lock is not None)
    assets = app.assets
    writer.add_pack(
        Member(name, data, "mesh" if name.endswith(".mesh") else "deflate")
        for name, data in assets.items()
        if name.startswith("filling/")
    )
    refs = json.loads(assets["api/references"])
    media: dict[str, bytes] = {}
    for row in refs.values():
        for key in ("image", "illustration"):
            if key in row:
                name = row[key].removeprefix("/")
                data = assets[name]
                suffix = Path(name).suffix
                if key == "illustration" and webp:
                    data = illustration_webp(data)
                    suffix = ".webp"
                path = "media/" + digest(data) + suffix
                media[path] = data
                row[key] = "./" + path
    writer.add_pack(
        [
            Member("api/references", canonical(refs)),
            *(Member("api/" + k, assets["api/" + k]) for k in ("session", "volumetric", "filling")),
        ]
    )
    manifest = writer.manifest()
    if lock:
        manifest = canonical(dict(json.loads(manifest), candidate=lock))
    files = {
        name: data
        for name, data in assets.items()
        if name.startswith("assets/") and not name.endswith("-renderer.txt")
    }
    html = assets["index.html"].decode()
    if html.count("</head>") != 1 or 'src="./assets/' not in html or "scanner/index.html" in assets:
        raise ValueError("Expected the standalone, relative-path Guides build")
    files["index.html"] = html.replace(
        "</head>", f'<meta name="guides-release" content="{digest(manifest)}"></head>'
    ).encode()
    files["release.json"] = manifest
    for name, data in (files | media).items():
        target = repo_file(output, name, exists=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    # The external receipt digest binds the entry page too, without a self-reference.
    inventory = {name: digest(raw) for name, raw in (files | media).items()}
    inventory.update({f"packs/{pin}.bin": pin for pin in writer.packs})
    receipt = canonical(inventory)
    (output / "inventory.json").write_bytes(receipt)
    shell = sum(map(len, files.values())) + len(receipt)
    packs = sum(writer.packs.values())
    images = sum(map(len, media.values()))
    return dict(
        scope="candidate" if lock else "private-rehearsal",
        releaseSha256=digest(receipt),
        packs=len(writer.packs),
        reusedPacks=writer.reused,
        members=len(writer.members),
        rawMemberBytes=sum(m["size"] for m in writer.members.values()),
        packBytes=packs,
        shellBytes=shell,
        mediaFiles=len(media),
        mediaBytes=images,
        totalBytes=packs + shell + images,
    )


def build(data: Path, output: Path, *, media: str = "none", previous: Path | None = None) -> dict:
    if media not in ("none", "originals", "illustration-webp", "selected"):
        raise ValueError("Unknown media profile")
    lock = pinned_inputs() if media == "selected" else None
    data = data.resolve(strict=True)
    output = output.absolute()
    if output.exists() or output != output.resolve() or output.is_relative_to(data):
        raise ValueError("Choose a fresh, unlinked output outside the input study")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        # Bundle only verified modules. Never let the compiler resolve imports
        # in the input tree or include an unrelated installed Three.js version.
        viewer = data / "inputs" / VIEWER
        modules = Path(tmp) / "viewer"
        modules.mkdir()
        for name, raw in viewer_files(viewer).items():
            (modules / Path(name).name).write_bytes(raw)
        license_item = next(
            x for x in viewer_lock(REPO)["resources"] if x["path"] == "vendor/LICENSE"
        )
        license_text = verify_bytes(
            repo_file(viewer, license_item["path"]).read_bytes(), license_item
        )
        build = Path(tmp) / "build"
        subprocess.run(
            [
                str(REPO / "node_modules/.bin/vite"),
                "build",
                "--mode",
                "portable",
                "--outDir",
                str(build),
            ],
            cwd=REPO / "sites/workbench/guides",
            env={
                **os.environ,
                "GUIDES_CANDIDATE": lock["study"] if lock else "",
                "GUIDES_VIEWER": str(modules / "three.module.js"),
            },
            check=True,
            stdout=sys.stderr,
        )
        app = mount(
            build,
            data / "inputs",
            data / "study",
            data / "filling",
            data / "media",
            guides_only=True,
            references=media not in ("none", "selected"),
        )
        if lock:
            prepare(app, data, lock)
        app.assets["assets/three-LICENSE.txt"] = (
            license_text
            + b"\n\nUltrasound Anatomy - model notices and licenses\n\n"
            + model_notices()
        )
        site = Path(tmp) / "site"
        site.mkdir(mode=0o700)
        report = assemble(
            app, site, previous=previous, webp=media == "illustration-webp", lock=lock
        )
        report["media"] = media
        subprocess.run(
            [
                "node",
                str(Path(__file__).with_name("verify.mjs")),
                str(site),
                "--expect",
                report["releaseSha256"],
            ],
            check=True,
            stdout=sys.stderr,
        )
        site.rename(output)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--media",
        choices=["none", "originals", "illustration-webp", "selected"],
        default="none",
        help="Only selected builds the hosting-independent candidate. All other profiles are private.",
    )
    parser.add_argument("--reuse", type=Path, help="Prior local rehearsal with reusable packs")
    args = parser.parse_args()
    try:
        print(json.dumps(build(args.data, args.out, media=args.media, previous=args.reuse)))
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"{e}\n")


if __name__ == "__main__":
    main()
