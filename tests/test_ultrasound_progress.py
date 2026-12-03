"""Exercise the Gallery progress card compiler with exact and stale review evidence."""

import importlib.util
import json
import unittest
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from assetkit.registry import RecordExportRef

TOOLS = Path(__file__).resolve().parents[1] / "sites/anatomy-gallery/tools"
spec = importlib.util.spec_from_file_location(
    "ultrasound_progress", TOOLS / "ultrasound_progress.py"
)
assert spec and spec.loader
progress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(progress)

AXES = ("fidelity", "form", "readability", "economy")
RUBRIC_HASH = "a" * 64
CHAPTER_HASH = "b" * 64
SELECTOR = dict(case="fixture-case", chapter="fixture-chapter", part="fixture-part")


class UltrasoundProgressTests(unittest.TestCase):
    def test_scores_use_the_current_evidenced_axis_floor(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            folder = repo / "development/asset-reviews/fixture"
            folder.mkdir(parents=True)
            ref = RecordExportRef(
                record="asset.record.json", asset="fixture:case:part", revision="r01", export="mesh"
            )
            key = f"{ref.asset}@{ref.revision}:{ref.export}"
            source_url = "https://example.invalid/fixture"
            owner = {"assetId": ref.asset, "sources": [{"sourceId": "fixture", "url": source_url}]}
            other = {"assetId": "fixture:case:other", "sources": [{"sourceId": "fixture"}]}
            mesh_path = repo / "fixture.mesh"
            mesh_path.write_bytes(b"synthetic packed mesh")
            identity = dict(
                bytes=mesh_path.stat().st_size,
                sha256=sha256(mesh_path.read_bytes()).hexdigest(),
                triangles=1,
            )
            export = SimpleNamespace(**identity, path=mesh_path.name, format="mesh")
            registry = SimpleNamespace(require_record_export=lambda ref: (None, None, export))
            pin = SimpleNamespace(
                asset_id=ref.asset,
                revision_id=ref.revision,
                export_id=ref.export,
                sha256=identity["sha256"],
                registration="native",
                requirement_id="part:fixture-part",
            )
            delivery = {
                "ultrasound:case:fixture-case:fixture-chapter": SimpleNamespace(runtime_pins=[pin])
            }
            measurements = folder / "measurements.json"
            measurements.write_text(json.dumps(dict(export=identity, previousSweep=None)))
            witness = folder / "witness.webp"
            witness.write_bytes(b"fixture witness")
            manifest_path = folder / "gallery-card.json"
            card = dict(
                review=SELECTOR,
                sourceId="fixture",
                adopted=True,
                figures=[dict(file=witness.name)],
                **dict.fromkeys(
                    (
                        "cardTitle",
                        "subtitle",
                        "revisionTitle",
                        "revisionLinkLabel",
                        "coordinateFrame",
                        "sourceLabel",
                        "detailsLabel",
                    ),
                    "Fixture",
                ),
            )

            for name, values, review_overrides, qualified, exemplar in (
                ("all-threes", [3, 3, 3, 3], {}, True, False),
                ("all-fours", [4, 4, 4, 4], {}, True, True),
                ("single-two", [2, 4, 3, 3], {}, False, False),
                ("zero", [0, 4, 4, 4], {}, False, False),
                ("missing-evidence", [None, 4, 4, 4], {}, False, False),
                ("unsubstantiated-score", [4, 4, 4, 4], {"scoreEvidence": {}}, None, None),
                ("prior", [4, 4, 4, 4], {"prior": True}, False, False),
                ("chapter-mismatch", [4, 4, 4, 4], {"chapterSha256": "c" * 64}, False, False),
                ("missing-chapter-binding", [4, 4, 4, 4], {}, False, False),
                ("mesh-mismatch", [4, 4, 4, 4], {"meshSha256": "d" * 64}, None, None),
                ("rubric-mismatch", [4, 4, 4, 4], {}, False, False),
            ):
                with self.subTest(name=name):
                    document = {
                        "schemaVersion": 2, "assets": [owner] if name == "all-threes" else [other, owner]
                    }
                    (repo / ref.record).write_text(json.dumps(document))
                    scores = dict(zip(AXES, values, strict=True))
                    record = dict(
                        **SELECTOR,
                        source="case",
                        revision=key,
                        task="Observe the fixture part",
                        reviewer="Fixture reviewer",
                        reviewedOn="2026-11-30",
                        rubric="asset-quality",
                        meshSha256=identity["sha256"],
                        chapterSha256=CHAPTER_HASH,
                        scores=scores,
                        scoreEvidence={
                            axis: "Fixture observation"
                            for axis, value in scores.items()
                            if value is not None
                        },
                        comparison={"candidate": "asset-reviews/fixture/witness.webp"},
                        disposition="Adopt within scope",
                        note="Frame and part specific",
                    )
                    record.update(review_overrides)
                    package = dict(
                        version=1,
                        records=[record],
                        rubricHash="e" * 64 if name == "rubric-mismatch" else RUBRIC_HASH,
                        measurementsSha256=sha256(measurements.read_bytes()).hexdigest(),
                        evidenceSha256={witness.name: sha256(witness.read_bytes()).hexdigest()},
                    )
                    (folder / "reviews.json").write_text(json.dumps(package))
                    destination = repo / name
                    chapter_bindings = {
                        SELECTOR["case"]: {SELECTOR["chapter"]: {SELECTOR["part"]: CHAPTER_HASH}}
                    }
                    if name == "missing-chapter-binding":
                        chapter_bindings = {}

                    errors = {
                        "unsubstantiated-score": "Unsubstantiated asset review score",
                        "mesh-mismatch": "evidence differs from the exact AssetKit revision",
                    }
                    context = (
                        self.assertRaisesRegex(ValueError, errors[name])
                        if name in errors
                        else nullcontext()
                    )
                    with context:
                        progress.prepare_card(
                            repo,
                            manifest_path,
                            card,
                            ref,
                            registry,
                            delivery,
                            destination,
                            rubric_hash=RUBRIC_HASH,
                            chapter_bindings=chapter_bindings,
                        )
                    if name in errors:
                        self.assertFalse(destination.exists())
                        continue
                    output = json.loads((destination / "record.json").read_bytes())
                    self.assertIs(output["qualified"], qualified)
                    self.assertIs(output["exemplar"], exemplar)
                    self.assertEqual(output["scores"], scores)
                    self.assertEqual(output["scope"], record["note"])
                    self.assertEqual(output["sourceUrl"], source_url)
