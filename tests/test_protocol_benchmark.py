"""A historical verdict or a good score cannot promote another scan."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from med_assets.ultrasound.ledger import digest, encode
from med_assets.ultrasound.protocol_benchmark import AXES, candidate, score
from med_assets.ultrasound.protocol_history import rulings


class BenchmarkTests(unittest.TestCase):
    def test_review_scope_and_holds(self):
        scope = {"holds": [], "view": "a", "candidate": {"captureSha256": "old"}}
        review = dict(
            scope=scope,
            scores=dict.fromkeys(AXES, 3),
            caps=[],
            misleading=False,
            reviewer="Fixture",
            observation="Both walls visible.",
        )
        self.assertIn("independent review", score(review, scope))
        for changes in ({"view": "alias"}, {"candidate": {"captureSha256": "new"}}):
            with self.assertRaisesRegex(ValueError, "Stale review scope"):
                score(review, scope | changes)
        for changes in (
            {"caps": ["missing"]},
            {"misleading": True},
            {"scores": dict.fromkeys(AXES, None)},
            {"scores": dict.fromkeys(AXES, 2)},
        ):
            self.assertEqual(score(review | changes, scope), "hold")
        for invalid in (True, 3.0, 5, -1):
            with self.assertRaises(ValueError):
                score(review | {"scores": dict.fromkeys(AXES, invalid)}, scope)
        scope["holds"].append("limited evidence")
        self.assertEqual(score(review, scope), "hold")

    def test_saved_capture_and_reference_drift(self):
        saved = {"primaryClinical": "other"}
        row = {"references": {"primaryClinical": "primary", "synthetic": {"sourceId": "target"}}}
        preset = dict(
            id="id",
            registration=dict(reference=saved, sourceAcquisition="left"),
            capture=dict(path="scan.png", sha256=digest(b"scan")),
        )
        with (
            TemporaryDirectory() as folder,
            patch("med_assets.ultrasound.protocol_benchmark.decode"),
        ):
            root = Path(folder)
            image = root / "scan.png"
            image.write_bytes(b"scan")
            self.assertEqual(
                candidate(root, preset, row, "study", "renderer")["primaryMatch"], "different"
            )
            saved["synthetic"] = {"sourceId": "target"}
            with self.assertRaisesRegex(ValueError, "cue binding"):
                candidate(root, preset, row, "study", "renderer")
            saved["primaryClinical"] = "primary"
            image.write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "Changed benchmark file"):
                candidate(root, preset, row, "study", "renderer")

    def test_ruling_identity_and_question(self):
        path = Path(__file__).resolve().parents[1] / "packages/contracts/fixtures.json"
        event = next(
            r["value"]
            for r in json.loads(path.read_bytes())
            if r["contract"] == "QualificationEvent" and r["valid"]
        )
        event["evidence"] = {"view": digest(event["claim"])}
        fields = ("gate", "claim", "evidence", "question", "options", "recommendation")
        event["packet"] = digest({k: event[k] for k in fields})
        receipt = encode(dict(decision=event, sha256=digest(event)))
        self.assertEqual(rulings(receipt), [event])
        with self.assertRaises(ValueError):
            rulings(receipt + b"\n" + receipt)
        event["question"] = "Changed?"
        with self.assertRaises(ValueError):
            rulings(encode(dict(decision=event, sha256=digest(event))))

    def test_pilot_requires_exact_control_and_media_order(self):
        from med_assets.ultrasound.protocol_history import pilot_evidence

        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "matched").mkdir()
            image = root / "matched/view_center.png"
            image.write_bytes(b"original")
            frame = {"files": {"png": digest(image.read_bytes())}}
            frames = {"view_center": frame}
            files = {}
            for name, data in {
                "matched/receipt.json": {"frames": frames},
                "pilot-measurements.json": {"view": {}},
            }.items():
                (root / name).write_bytes(encode(data))
                files[name] = digest(data)
            manifest = {"files": files, "verifier": "test"}
            original = {"source": "old", "controls": list(frames), "media": ["one", "two"]}
            frozen = {"view": original}
            proof = dict(frame=frame, source="old", verifier="test", controlsPin=digest(frames))
            pilots = {"view": dict(measurements=digest(proof), media=digest(original["media"]))}
            result = pilot_evidence(root, manifest, frozen, pilots)
            self.assertEqual(result["view"]["measurements"], proof)
            original["media"].reverse()
            with self.assertRaisesRegex(ValueError, "Changed historical comparison"):
                pilot_evidence(root, manifest, frozen, pilots)
            original["media"].reverse()
            image.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed benchmark file"):
                pilot_evidence(root, manifest, frozen, pilots)
