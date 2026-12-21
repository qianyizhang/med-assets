"""Adopted pilot evidence stays bound to the selected ledger and measured cuts."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from med_assets.ultrasound.protocol_specs import LESSON
from med_assets.ultrasound.qualification.ledger import digest, encode
from med_assets.ultrasound.qualification.proofs import (
    CCA,
    RENAL,
    STONE,
    check_frames,
    controls,
    visible,
)

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.baseline import checkpoint


class PilotEvidenceTest(unittest.TestCase):
    def test_checkpoint_rejects_replaced_file_or_ledger(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            owner = root / LESSON / "qualification"
            owner.mkdir(parents=True)
            ledger = digest("ledger")
            raw = encode(dict(version="issued", files={"captures/captures.ndjson": ledger}))
            selected = dict(version="issued", capturesSha256=ledger, manifestSha256=digest(raw))
            (owner / "candidate-v02.json").write_bytes(raw)
            (owner / "adoption.json").write_bytes(encode(selected))
            (root / "manifest.json").write_bytes(raw)
            self.assertEqual(checkpoint(root, root)["version"], "issued")
            (owner / "adoption.json").write_bytes(
                encode(dict(selected, capturesSha256=digest("other")))
            )
            with self.assertRaisesRegex(ValueError, "selection"):
                checkpoint(root, root)
            (root / "manifest.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                checkpoint(root, root)

    @staticmethod
    def files(arm):
        return {ext: digest([arm, ext]) for ext in ("png", "labels", "overlay.png")}

    def setUp(self):
        arms = ["minus2", "minus", "center", "plus", "plus2", "restore"]
        self.plan = dict(bundle="fixture", trials=[dict(id=CCA, arm=a) for a in arms])
        self.frames = {
            f"{CCA}_{a}": dict(files=self.files("center" if a == "restore" else a)) for a in arms
        }
        self.receipt = dict(bundle="fixture", frames=self.frames)
        self.cuts = [dict(files=self.files(a)) for a in arms[:5]]
        self.report = {CCA: dict(cuts=self.cuts)}

    def test_missing_and_repeated_frames(self):
        check_frames(self.plan, self.receipt, self.report)
        self.plan["trials"].append(self.plan["trials"][0])
        with self.assertRaisesRegex(ValueError, "repeated"):
            check_frames(self.plan, self.receipt, self.report)
        self.plan["trials"].pop()
        del self.frames[CCA + "_plus"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            check_frames(self.plan, self.receipt, self.report)

    def test_missing_label_file(self):
        del self.frames[CCA + "_center"]["files"]["labels"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            check_frames(self.plan, self.receipt, self.report)

    def test_shifted_neighbor_and_failed_return(self):
        self.cuts[3], self.cuts[4] = self.cuts[4], self.cuts[3]
        with self.assertRaisesRegex(ValueError, "spatial"):
            check_frames(self.plan, self.receipt, self.report)
        self.cuts[3], self.cuts[4] = self.cuts[4], self.cuts[3]
        self.frames[CCA + "_restore"]["files"] = self.files("different")
        with self.assertRaisesRegex(ValueError, "return"):
            check_frames(self.plan, self.receipt, self.report)

    def test_carotid_requires_both_lumina_and_two_tilt_controls(self):
        cut = dict(
            samples={"3": 1, "12": 10},
            nativeLumina=2,
            displayedLumina=2,
            margins=[1, 1],
            columns=1,
            wallContrast=1,
        )
        self.assertTrue(visible(CCA, cut))
        self.assertFalse(visible(CCA, dict(cut, nativeLumina=1)))
        for tilt, expected in [([9, 8], True), ([9], False), ([9, 10], False)]:
            self.assertEqual(controls(CCA, dict(cuts=[cut] * 5, controls={"tilt": tilt})), expected)

    def test_gallstone_and_renal_controls(self):
        stone = dict(shadowDrop=1, bright=3, bileMedian=2, rays=2, x=2)
        cut = dict(samples={"10": 1, "11": 1, "16": 1}, stone=stone)
        control = dict(
            off=0, supine=dict(stone, x=5), supineParts={"calculus-supine": {"localized": 1}}
        )
        self.assertTrue(
            visible(STONE, cut) and controls(STONE, dict(cuts=[cut] * 5, controls=control))
        )
        self.assertFalse(controls(STONE, dict(cuts=[cut] * 5, controls=dict(control, off=1))))
        renal = dict(samples={"14": 1}, fluidSpan=4, kidneySpan=9, parenchymaContrast=1)
        self.assertTrue(visible(RENAL, renal))
        self.assertFalse(visible(RENAL, dict(renal, fluidSpan=3)))
        self.assertFalse(
            controls(RENAL, dict(cuts=[renal] * 5, controls=dict(normal=1, transverse=1)))
        )
