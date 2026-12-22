"""Portable Gallery release checks for the exact Worked delivery projection."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from assetkit.ultrasound.chapter_survey import check_release_files
from med_assets.ultrasound.delivery import LOCK
from med_assets.ultrasound.player import PLAYER_PREFIX, file_claims_sha256

SWEEP = "worked/tours/echo/example-sweep.html"
GROUP = "worked/mesh-delivery/group.bin"
ADAPTER = "worked/scene.adapter.delivery.mjs"
SCENE = "worked/scene.js"
MODEL = "worked/cases/echo/part.mesh"


def claims(files):
    return {path: {"sha256": sha256(data).hexdigest(), "bytes": len(data)} for path, data in files.items()}


class WorkedDeliveryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.issued = {SCENE: b"scene", MODEL: b"mesh", SWEEP: b"source"}
        self.delivery = {GROUP: b"packed", ADAPTER: b"adapter", SWEEP: b"delivered"}
        self.standalone = {"abdomen-tours.js": b"tour"}
        self.catalog = {"objects": {
            claim["sha256"]: {"bytes": claim["bytes"], "paths": [path.removeprefix("worked/")]}
            for path, claim in claims(self.issued).items()
        }}
        lock = self.root / LOCK
        lock.parent.mkdir(parents=True)
        lock.write_text(json.dumps({
            "issuedSweepsSha256": file_claims_sha256(claims({SWEEP: self.issued[SWEEP]})),
            "deliverySha256": file_claims_sha256(claims(self.delivery)),
        }))

    def verify(self, files):
        with TemporaryDirectory(dir=self.root) as player:
            directory = Path(player)
            for path, data in files.items():
                target = directory / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            # Re-seal each negative fixture. The independent manifest and bytes agree.
            routes = {PLAYER_PREFIX + path: claim for path, claim in claims(files).items()}
            raw = json.dumps({"version": 1, "routes": routes}).encode()
            manifest = self.root / "manifest.json"
            manifest.write_bytes(raw)
            return check_release_files(
                self.root, directory, manifest, sha256(raw).hexdigest(), self.catalog,
                file_claims_sha256(claims(self.standalone)),
            )

    def test_issued_and_grouped_players_keep_the_same_native_contract(self):
        original = self.issued | self.standalone
        self.assertEqual(self.verify(original), len(original))
        grouped = original | self.delivery
        self.assertEqual(self.verify(grouped), len(grouped))
        for name, expected in (
            (MODEL, "catalog binding"),
            (SCENE, "catalog binding"),
            ("abdomen-tours.js", "Standalone render inputs"),
            ("worked/unlisted.js", "new"),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, expected):
                self.verify(grouped | {name: b"replacement"})

    def test_resealed_manifest_cannot_change_either_side_of_delivery(self):
        files = self.standalone | self.issued | self.delivery
        for path in [*self.delivery, "worked/mesh-delivery/extra.bin", "worked/new.delivery.mjs"]:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "Worked mesh delivery"):
                self.verify(files | {path: b"unexpected"})
        for path in self.delivery:
            with self.subTest(missing=path), self.assertRaisesRegex(ValueError, "Worked mesh delivery"):
                self.verify({key: data for key, data in files.items() if key != path})
        objects = self.catalog["objects"]
        objects["0" * 64] = objects.pop(sha256(self.issued[SWEEP]).hexdigest())
        with self.assertRaisesRegex(ValueError, "Worked mesh delivery"):
            self.verify(files)
