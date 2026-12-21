"""Select only declared lesson and measurement inputs for local replay."""

from pathlib import Path

from med_assets.ultrasound.protocol_specs import LESSON, SPECS, ProtocolSpecs

from .proofs import VERIFIER_ROOT, VERIFIER_SOURCES

OWNER = LESSON / "qualification"
CATALOG = (
    "carotid-neighbors.json",
    "regional-sweep-v1.json",
    "reference-scopes-v1.json",
    "scope-v2.json",
)
BASELINE = (
    "scope-v1.json",
    "candidate-v02.json",
    "adoption.json",
    "pilot-reviews-v02.json",
    "rulings.ndjson",
)


def lesson_files(source: Path, *, baseline: bool) -> frozenset[Path]:
    """Keep live aliases in both modes. Only an issued baseline needs its old index and rulings."""
    paths = {SPECS / "exemptions.json", *(OWNER / name for name in CATALOG)}
    catalogs = [ProtocolSpecs(source)]
    if baseline:
        catalogs.append(ProtocolSpecs(source, v02=True))
        paths.update(OWNER / name for name in BASELINE)
        paths.update(VERIFIER_ROOT / name for name in VERIFIER_SOURCES)
    for specs in catalogs:
        paths.update(specs.documents)
        paths.update(
            SPECS / "targets" / f"{view}.svg"
            for view, row in specs.authored.items()
            if "targetTissueOverlay" in row["references"]
        )
    return frozenset(paths)
