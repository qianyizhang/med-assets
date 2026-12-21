"""Fork a verified baseline selection without copying rulings, media or the volume."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import repo_file
from med_assets.ultrasound.protocol_specs import ProtocolSpecs
from med_assets.ultrasound.qualification.captures import CaptureStore
from med_assets.ultrasound.qualification.ledger import digest

LEDGER = "captures.ndjson"


def preview_path(repo: Path, path: Path, inputs: Path, baseline: Path) -> Path:
    target = path.absolute()
    artifacts = repo / ".artifacts"
    protected = (inputs.resolve(), baseline.resolve(), artifacts / "ultrasound-workbench")
    if (
        target.resolve() != target
        or target.is_symlink()
        or artifacts not in target.parents
        or any(target.is_relative_to(root) or root.is_relative_to(target) for root in protected)
    ):
        raise ValueError(
            "Choose an independent, unlinked preview inside this checkout's .artifacts"
        )
    return target


def fork(store: CaptureStore, target: Path) -> None:
    if target.exists() or target.is_symlink():
        raise ValueError("Fork requires a new directory")
    ledger = repo_file(store.root, LEDGER).read_bytes()
    if not store.ledger_pin or digest(ledger) != store.ledger_pin:
        raise ValueError("Expected the pinned baseline capture ledger")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "preview"
        stage.mkdir(mode=0o700)
        for item in store.selections().values():
            if store.check(item) != "current":
                raise ValueError("Cannot fork a stale or missing scan")
            name = item["scan"] + ".png"
            raw = repo_file(store.root, name).read_bytes()
            if digest(raw) != item["scan"]:
                raise ValueError("Scan changed during fork")
            (stage / name).write_bytes(raw)
        (stage / LEDGER).write_bytes(ledger)
        if target.exists() or target.is_symlink():
            raise ValueError("Preview appeared during preparation")
        stage.rename(target)


def open_preview(store: CaptureStore, inputs: Path, target: Path) -> CaptureStore:
    """Bind a local append-only fork to its issued starting ledger and live lesson routes."""
    ledger = repo_file(target, LEDGER)
    if ledger.stat().st_nlink != 1:
        raise ValueError("Preview ledger must be an independent file")
    original = repo_file(store.root, LEDGER).read_bytes()
    with ledger.open("rb") as stream:
        if (
            not store.ledger_pin
            or digest(original) != store.ledger_pin
            or stream.read(len(original)) != original
        ):
            raise ValueError("Preview does not start with this baseline selection")
    return replace(store, root=target, specs=ProtocolSpecs(inputs), ledger_pin=None, candidate=None)
