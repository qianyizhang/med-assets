"""Immutable Standard captures selected per modeled acquisition in local preview."""

import base64
import fcntl
import io
import os
from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from struct import iter_unpack
from typing import Any

from med_assets.artifacts import repo_file
from med_assets.contracts import validate
from med_assets.ultrasound.modeled_acquisition import ModeledAcquisition, modeled_acquisition
from med_assets.ultrasound.protocol_specs import ProtocolSpecs
from med_assets.ultrasound.receipt import anatomy_pins, check_region_selection, check_scan_geometry

from .ledger import Row, digest, encode, read


def binding(specs: ProtocolSpecs, view: str, chapter: str) -> Row:
    if view in specs.aliases:
        raise ValueError("A historical alias cannot issue a new capture binding")
    row = specs.authored[view]
    refs = row["references"]
    if chapter not in row["governs"]:
        raise ValueError("Chapter does not belong to view")
    overlay = refs.get("targetTissueOverlay", {})
    return dict(
        version=3,
        viewId=view,
        chapter=chapter,
        primary=digest(specs.primary(view)),
        companions=[digest(item) for item in specs.companions(view)],
        target=overlay.get("syntheticSha256"),
        overlay=overlay.get("sha256"),
        scope=digest(refs),
        rubric=digest(row.get("rubric")),
        task=digest(
            [row["ask"], row["purpose"], row["mustExclude"], specs.landmark_sources(view, chapter)]
        ),
    )


@lru_cache(maxsize=128)
def pixels(raw: bytes) -> str:
    """Validate a Standard scan using the optional Workbench Pillow installation."""
    try:
        image_module = import_module("PIL.Image")
    except ModuleNotFoundError as error:
        if error.name != "PIL":
            raise
        raise RuntimeError("Install Pillow to verify Workbench captures") from error

    with image_module.open(io.BytesIO(raw), formats=("PNG",)) as image:
        if image.size != (500, 350):
            raise ValueError("Expected a 500 × 350 PNG")
        rgba = image.convert("RGBA")
        data = rgba.tobytes()
        if any(
            a != 255 or (r, g, b) != (7, 11, 16) and not r == g == b
            for r, g, b, a in iter_unpack("4B", data)
        ):
            raise ValueError("Expected an opaque Standard scan")
        if not sum(rgba.getchannel("R").histogram()[11:]):
            raise ValueError("Empty Standard scan")
        return digest(data)


@dataclass
class CaptureStore:
    root: Path
    bundle: str
    renderer: str
    specs: ProtocolSpecs
    presets: dict[str, Any]
    regions: dict[str, Any]
    ledger_pin: str | None = None
    candidate: Row | None = None

    def acquisition(self, view: str) -> ModeledAcquisition:
        # A regional preset supplies the representative only. A held control can
        # have a preset for comparison without becoming selectable evidence.
        acquisition = modeled_acquisition(self.specs, view)
        if acquisition is None or view not in self.presets:
            raise ValueError(f"No selectable modeled acquisition for {view}")
        return acquisition

    def receipt(self, view: str, settings: Row, raw: bytes) -> Row:
        acquisition = self.acquisition(view)
        if view != acquisition.view_id:
            raise ValueError("A retired preset can only replay its historical selection")
        validate("VolumetricSettings", settings)
        preset = self.presets[view]
        region = self.regions[preset["regionId"]]
        check_scan_geometry(settings["pose"], settings["windowMm"])
        check_region_selection(region, settings)
        if settings["console"]["mode"] != 0 or settings.get("variantId") != preset.get("variantId"):
            raise ValueError("Expected Standard scan at the selected phase")
        return dict(
            binding=binding(self.specs, view, acquisition.chapter_ref),
            bundle=self.bundle,
            renderer=self.renderer,
            anatomy=anatomy_pins(region, settings),
            phase=preset.get("phase"),
            settings=settings,
            scan=digest(raw),
            pixels=pixels(raw),
        )

    def replay(self, stream) -> tuple[dict[str, Row], dict[str, str]]:
        captures: dict[str, Row] = {}
        selected: dict[str, str] = {}
        stream.seek(0)
        for line in stream:
            event = read(line)
            capture = event["receipt"]
            key = event["id"]
            scope = capture["binding"]
            view = scope["viewId"]
            route = scope["chapter"]
            if (
                key != digest(capture)
                or capture["bundle"] != self.bundle
                or capture["renderer"] != self.renderer
            ):
                raise ValueError("Capture integrity or regional mount changed")
            if event["previous"] != selected.get(route):
                raise ValueError("Invalid selection chain")
            if route != self.acquisition(view).chapter_ref:
                raise ValueError("Unknown acquisition route")
            captures[key] = capture
            selected[route] = key
        return captures, selected

    def selections(self) -> dict[str, Row]:
        with repo_file(self.root, "captures.ndjson").open("rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            if self.ledger_pin:
                raw = stream.read()
                if digest(raw) != self.ledger_pin:
                    raise ValueError("Baseline capture ledger changed")
                captures, selected = self.replay(io.BytesIO(raw))
            else:
                captures, selected = self.replay(stream)
        return {route: {"id": key, **captures[key]} for route, key in selected.items()}

    def check(self, capture: Row) -> str:
        view = capture["binding"]["viewId"]
        try:
            raw = repo_file(self.root, capture["scan"] + ".png").read_bytes()
            current = self.receipt(view, capture["settings"], raw)
        except (OSError, ValueError):
            return "missing or invalid scan"
        return "current" if digest(current) == capture["id"] else "stale evidence"

    def save(
        self, view: str, settings: Row, raw: bytes, previous: str | None, expected: str
    ) -> str:
        if self.ledger_pin:
            raise ValueError("Baseline captures are immutable")
        receipt = self.receipt(view, settings, raw)
        key = digest(receipt)
        route = receipt["binding"]["chapter"]
        if digest(receipt["binding"]) != expected:
            raise ValueError("References or rubric changed")
        with repo_file(self.root, "captures.ndjson").open("r+b") as stream:
            if os.fstat(stream.fileno()).st_nlink != 1:
                raise ValueError("Preview capture ledger must be independent")
            fcntl.flock(stream, fcntl.LOCK_EX)
            _, selected = self.replay(stream)
            name = receipt["scan"] + ".png"
            path = repo_file(self.root, name, exists=False)
            if selected.get(route) == key:
                if path.read_bytes() != raw:
                    raise ValueError("Existing scan changed")
                return key
            if selected.get(route) != previous:
                raise ValueError("Selected capture changed. Reload the view.")
            if path.exists():
                if path.read_bytes() != raw:
                    raise ValueError("Existing scan changed")
            else:
                with path.open("xb") as out:
                    out.write(raw)
                    out.flush()
                    os.fsync(out.fileno())
            stream.write(encode(dict(id=key, receipt=receipt, previous=previous)) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        return key

    def submit(self, data: Row) -> Row:
        validate("QualificationSave", data)
        if (data["bundle"], data["renderer"]) != (self.bundle, self.renderer):
            raise ValueError("Stale acquisition mount")
        key = self.save(
            data["viewId"],
            data["settings"],
            base64.b64decode(data["image"], validate=True),
            data["previous"],
            data["binding"],
        )
        return {"identity": key, "iteration": "regional-" + key}
