"""Check the read-only catalog boundary without mounting a private study."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from med_assets.ultrasound.protocol_specs import LESSON, SPECS
from med_assets.ultrasound.qualification import assembly
from med_assets.ultrasound.qualification.ledger import digest, encode
from med_assets.ultrasound.qualification.report import qualify

ROOT = Path(__file__).resolve().parents[1]


class AssemblyTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.inputs = Path(temporary.name)
        owner = self.inputs / LESSON / "qualification"
        owner.mkdir(parents=True)
        specs = self.inputs / SPECS
        specs.mkdir()
        examples = {
            item["contract"]: item["value"]
            for item in json.loads((ROOT / "packages/contracts/fixtures.json").read_bytes())
            if item["valid"]
        }
        family = examples["ProtocolViewFamily"]
        row = family["views"][0]
        self.view = row["id"]
        self.route = row["representative"]
        row["landmarkSources"] = {}
        del row["references"]["clinicalCompanions"], row["references"]["synthetic"]
        row["governs"].extend(family["comparison"]["cases"])
        for name, doc in {
            "index": examples["ProtocolViewIndex"],
            "breast": family,
            "references": examples["ReferenceCatalog"],
            "exemptions": {"exemptions": []},
        }.items():
            (specs / (name + ".json")).write_bytes(encode(doc))
        for name, doc in {
            "carotid-neighbors": {"viewId": "other"},
            "regional-sweep-v1": {"overlays": {}},
            "reference-scopes-v1": {"views": {}},
            "scope-v2": {"active": [self.view], "held": [], "deferred": []},
        }.items():
            (owner / (name + ".json")).write_bytes(encode(doc))
        self.graph = dict(requirements=[], placements={}, exports={}, derived=[], holds={})
        self.resolve = self.enterContext(patch.object(assembly, "anatomy", return_value=self.graph))

    def test_no_mount_or_rulings(self):
        snapshot, paths = assembly.assemble(ROOT, self.inputs)
        report = qualify(snapshot)
        self.assertEqual(report["profile"], "checkout")
        self.assertFalse(report["reviewWritable"])
        self.assertFalse(report["history"])
        self.assertEqual(report["views"][0]["selection"]["state"], "missing")
        self.assertEqual(report["views"][0]["media"][0]["state"], "offline")
        self.assertFalse(paths)
        self.assertEqual(self.resolve.call_args.args[0], ROOT)

    def test_reject_scope_drift(self):
        (self.inputs / LESSON / "qualification/scope-v2.json").write_bytes(
            encode(dict(active=[], held=[], deferred=[self.view]))
        )
        with self.assertRaisesRegex(ValueError, "Inconsistent active"):
            assembly.assemble(ROOT, self.inputs)

    def test_old_binding_never_serves_the_selected_image(self):
        store = Mock(
            ledger_pin=None, candidate=None, bundle=digest("bundle"), renderer=digest("renderer")
        )
        store.selections.return_value = {
            self.route: dict(
                id=digest("old"), binding={"target": None, "overlay": None}, scan=digest("scan")
            )
        }
        store.check.return_value = "current"
        snapshot, paths = assembly.assemble(ROOT, self.inputs, store)
        self.assertEqual(snapshot.profile, "preview")
        self.assertEqual(snapshot.views[0]["row"]["selection"]["state"], "stale evidence")
        self.assertFalse(paths)

    def test_missing_placement_preserves_the_source_limit(self):
        self.graph["requirements"].append(
            dict(
                view=self.view,
                chapter=self.route,
                landmark="edge",
                kind="part",
                limit="unavailable",
                placements=[],
                missing=["wall"],
                incompatible=[],
            )
        )
        snapshot, _ = assembly.assemble(ROOT, self.inputs)
        (use,) = snapshot.uses
        self.assertEqual(
            (use["role"], use["local"], use["limit"]), ("Missing", "wall", "unavailable")
        )
        self.assertEqual(qualify(snapshot)["views"][0]["gates"]["G5"], "MISSING")
