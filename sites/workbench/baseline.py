"""Mount the adopted local Workbench evidence without changing its files."""

from pathlib import Path

from med_assets.artifacts import repo_file
from med_assets.ultrasound.protocol_specs import LESSON, ProtocolSpecs
from med_assets.ultrasound.qualification.captures import CaptureStore
from med_assets.ultrasound.qualification.ledger import Row, digest, read
from sites.workbench.volumetric import RegionalBundle


def checkpoint(inputs: Path, root: Path) -> Row:
    owner = inputs / LESSON / "qualification"
    selected = read(repo_file(owner, "adoption.json").read_bytes())
    raw = repo_file(root, "manifest.json").read_bytes()
    if (
        digest(raw) != selected["manifestSha256"]
        or raw != repo_file(owner, "candidate-v02.json").read_bytes()
    ):
        raise ValueError("Different baseline checkpoint")
    manifest = read(raw)
    if (
        manifest["version"] != selected["version"]
        or manifest["files"]["captures/captures.ndjson"] != selected["capturesSha256"]
    ):
        raise ValueError("Different baseline version or selection")
    return manifest


def open_baseline(inputs: Path, root: Path) -> tuple[RegionalBundle, CaptureStore, Path]:
    """Check the adopted mount and selections. Verify matched proofs during report assembly."""
    pins = checkpoint(inputs, root)
    bundle = RegionalBundle(root / "bundle")
    if bundle.digest != pins["bundle"] or bundle.manifest["renderer"] != pins["renderer"]:
        raise ValueError("Baseline evidence differs from adopted pins")
    store = CaptureStore(
        root / "captures",
        bundle.digest,
        pins["renderer"],
        ProtocolSpecs(inputs, v02=True),
        dict(bundle.presets),
        dict(bundle.regions),
        pins["files"]["captures/captures.ndjson"],
        pins,
    )
    scope = repo_file(inputs / LESSON / "qualification", "scope-v1.json")
    expected = set(read(scope.read_bytes())["active"])
    selected = store.selections()
    if (
        len(selected) != len(expected)
        or {c["binding"]["viewId"] for c in selected.values()} != expected
    ):
        raise ValueError("Different baseline capture selection")
    return bundle, store, root / "media"
