"""Reference media uses explicit content pins. No fallback to board or another session."""

from importlib import import_module
from io import BytesIO
from math import ceil
from pathlib import Path
from xml.etree import ElementTree

from med_assets.artifacts import repo_file
from med_assets.ultrasound.protocol_specs import SPECS, ProtocolSpecs

from .ledger import Row, digest
from .protocol_overlay import check_overlay, rubric_digest


def references(specs: ProtocolSpecs, view: str) -> list[Row]:
    output = []
    for label, source in [
        ("Clinical", specs.primary(view)),
        *((r["role"], r["reference"]) for r in specs.companions(view)),
    ]:
        item = source.get("selection") or source
        if item.get("sha256"):
            output.append(
                dict(
                    kind="clinical",
                    label=label,
                    sha256=item["sha256"],
                    credit=" · ".join(
                        str(source.get(k) or "") for k in ("title", "credit", "license")
                    ),
                )
            )
    for target in specs.synthetic_bindings(view):
        source = specs.sources[target["sourceId"]]
        output.append(
            dict(
                kind="synthetic",
                label="Synthetic teaching target",
                sha256=source["blobSha256"],
                credit=source["provider"],
            )
        )
    overlay = specs.authored[view]["references"].get("targetTissueOverlay")
    if overlay:
        output.extend(
            [
                dict(
                    kind="synthetic",
                    label="Synthetic draft",
                    sha256=overlay["syntheticSha256"],
                    credit="Generated · not a patient scan",
                ),
                dict(
                    kind="overlay",
                    label="Target tissue overlay",
                    sha256=overlay["sha256"],
                    credit="Material catalog v1",
                ),
            ]
        )
    return output


def raster_support(raw: bytes) -> None:
    """Require an interior pixel on the stamped 1536 × 1126 grid for every normalized path."""
    for group in ElementTree.fromstring(raw):
        for path in group:
            tokens = iter(path.attrib["d"].split())
            points = []
            for op in tokens:
                if op == "Z":
                    break
                controls = [
                    (float(next(tokens)) * 15.36, float(next(tokens)) * 11.26)
                    for _ in range({"M": 1, "L": 1, "Q": 2, "C": 3}[op])
                ]
                if len(controls) == 1:
                    points.extend(controls)
                    continue
                start = points[-1]
                for step in range(1, 65):
                    t = step / 64
                    curve = [start, *controls]
                    while len(curve) > 1:
                        curve = [
                            (x + (u - x) * t, y + (v - y) * t)
                            for (x, y), (u, v) in zip(curve, curve[1:], strict=False)
                        ]
                    points.append(curve[0])
            edges = list(zip(points, points[1:] + points[:1], strict=True))
            for line in range(102, 1126):
                y = line + 0.5
                hits = sorted(
                    x + (y - a) * (z - x) / (b - a)
                    for (x, a), (z, b) in edges
                    if min(a, b) <= y < max(a, b)
                )
                if any(
                    ceil(left - 0.5) + 0.5 < right
                    for left, right in zip(hits[::2], hits[1::2], strict=True)
                ):
                    break
            else:
                raise ValueError("Empty tissue region")


def decode(raw: bytes, stamped: bool = False) -> None:
    try:
        image_module = import_module("PIL.Image")
    except ModuleNotFoundError as error:
        if error.name != "PIL":
            raise
        raise RuntimeError("Install Pillow to inspect Workbench media") from error

    with image_module.open(BytesIO(raw), formats=("PNG", "WEBP", "JPEG", "GIF")) as image:
        if stamped and image.size != (1536, 1126):
            raise ValueError("Unexpected stamped target dimensions")
        image.load()


def inspect(
    repo: Path, root: Path | None, specs: ProtocolSpecs, view: str, paths: dict[str, Path]
) -> list[Row]:
    items = references(specs, view)
    for media in items:
        pin = media["sha256"]
        overlay = media["kind"] == "overlay"
        media["state"] = "offline"
        if root is None and not overlay:
            continue
        try:
            path = (
                repo_file(repo, (SPECS / "targets" / f"{view}.svg").as_posix(), exists=False)
                if overlay
                else repo_file(root or repo, pin, exists=False)
            )
            raw = path.read_bytes()
            if digest(raw) != pin:
                media["state"] = "stale"
                continue
            if overlay:
                row = specs.authored[view]
                pins = row["references"]["targetTissueOverlay"]
                if (
                    pins["rubricSha256"] != rubric_digest(row)
                    or pins["clinicalSha256"]
                    != specs.sources[row["references"]["primaryClinical"]]["blobSha256"]
                ):
                    raise ValueError("Stale overlay context")
                landmarks = row["landmarks"]
                check_overlay(raw, landmarks)
                raster_support(raw)
            else:
                decode(raw, media["label"] == "Synthetic draft")
            paths[pin] = path
            media["state"] = "verified"
        except FileNotFoundError:
            media["state"] = "missing"
        except (OSError, ValueError, ElementTree.ParseError):
            media["state"] = "invalid"
    return items
