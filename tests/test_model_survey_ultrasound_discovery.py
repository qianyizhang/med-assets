"""Exercise retained worked geometry through the standalone freezer and builder."""

import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from assetkit.ultrasound.runtime import RUNTIME_PACKAGE, STANDALONE_FILES

TOOLS = Path(__file__).resolve().parents[1] / "sites/anatomy-gallery/tools"
sys.path.insert(0, str(TOOLS))
try:
    import ultrasound_discovery as discovery
finally:
    sys.path.remove(str(TOOLS))


class RetainedDiscoveryGeometryTests(unittest.TestCase):
    def setUp(self):
        self.scratch = self.enterContext(TemporaryDirectory())
        self.root = Path(self.scratch)
        self.package = self.root / discovery.STUDY / discovery.PACKAGE
        self.package.mkdir(parents=True)
        (self.package.parent / "carotid-survey").mkdir()
        self.write(self.package.parent / "carotid-survey/sources.json", {})
        self.write(self.package.parent / "pregnancy-stages.json", {})
        self.write(self.root / "sites/anatomy-gallery/viewer.lock.json", {"resources": []})
        self.viewer = self.root / "viewer"
        self.player = self.root / "player"
        self.routes = self.root / "routes.json"
        self.assembled = self.root / "study-build"
        self.payload = b"exact historic geometry"
        self.digest = sha256(self.payload).hexdigest()
        self.member = f"geometry/{self.digest}.mesh"
        self.worked = self.package.parent / "gallery-worked"
        self.set_worked_reader(True)

        registry = SimpleNamespace(iter_exports=lambda: ())
        self.enterContext(patch.object(discovery.AssetRegistry, "load", return_value=registry))
        self.enterContext(patch.multiple(discovery, NOTICES=(), PLAYER=()))
        self.poses = [{} for _ in range(49)]
        self.tours = [
            {"id": slug, "keyframes": [], "meshSha256": {}} for slug in ("owner", "other")
        ]
        for tour in self.tours:
            root = self.assembled / "sweeps" / tour["id"]
            self.script(root / "sweep.js", "sweep", self.poses)
            for name in discovery.media_names(tour, len(self.poses)):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"same scan bytes")
        self.script(self.assembled / "references.js", "abdomenReferences", {})
        self.write_study_catalog()

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(discovery.encoded(content))

    @staticmethod
    def script(path, name, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"const {name} = ".encode() + discovery.encoded(content).rstrip() + b";\n")

    def set_worked_reader(self, used):
        items = (
            {
                self.digest: {
                    "standalone": self.member,
                    "bytes": len(self.payload),
                    "paths": ["sweeps/owner/scenes/context.mesh"],
                }
            }
            if used
            else {}
        )
        catalog = self.worked / "catalog.json"
        self.write(catalog, {"objects": items})
        self.write(self.worked / "receipt.json", {"catalog": discovery.identity(catalog)})

    def write_study_catalog(self):
        self.script(self.assembled / "abdomen-tours.js", "abdomenTours", self.tours)
        hashes = {tour["id"]: tour["meshSha256"] for tour in self.tours}
        self.write(
            self.assembled / "development/asset-inventory.json",
            {"sweepHashes": hashes, "teachingTours": []},
        )

    def seed_frozen_package(self, claimed_owner="owner", payload=None):
        catalog = self.package / "catalog.json"
        if payload is None:
            payload = self.payload
        packs = {}
        for tour in self.tours:
            slug = tour["id"]
            path = self.package / f"{slug}.zip"
            with ZipFile(path, "w") as archive:
                if slug == "owner":
                    discovery.member(archive, self.member, payload)
                discovery.member(archive, "poses.json", discovery.encoded(self.poses))
                for name in discovery.media_names(tour, len(self.poses)):
                    discovery.member(archive, name, b"same scan bytes")
            packs[slug] = discovery.identity(path)
        self.write(
            catalog,
            {
                "tours": self.tours,
                "references": {},
                "retainedGeometry": {self.digest: claimed_owner},
            },
        )
        self.write(
            self.package / "receipt.json", {"catalog": discovery.identity(catalog), "packs": packs}
        )

    def test_freeze_carries_exact_member_and_prepare_restores_its_route(self):
        self.seed_frozen_package()
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        self.assertEqual(
            discovery.read(fresh / "catalog.json")["retainedGeometry"], {self.digest: "owner"}
        )
        with ZipFile(fresh / "owner.zip") as pack:
            self.assertEqual(pack.read(self.member), self.payload)
        self.package.rename(self.root / "prior")
        fresh.rename(self.package)
        discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)
        self.assertEqual((self.player / self.member).read_bytes(), self.payload)
        route = discovery.read(self.routes)[f"/ultrasound-player/{self.member}"]
        self.assertEqual(route["packOwner"], "player/sweeps/owner")
        self.assertEqual(route["sha256"], self.digest)

    def test_prepare_stages_package_runtime_and_refuses_missing_probe_module(self):
        self.seed_frozen_package()
        package = self.root / RUNTIME_PACKAGE
        package.mkdir(parents=True)
        for name in STANDALONE_FILES:
            (package / name).write_bytes(b"canonical " + name.encode())
        (self.root / discovery.STUDY / "scene.js").write_bytes(b"frozen recipe witness")
        with patch.object(discovery, "PLAYER", STANDALONE_FILES):
            discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)
            routes = discovery.read(self.routes)
            for name in STANDALONE_FILES:
                raw = (package / name).read_bytes()
                self.assertEqual((self.player / name).read_bytes(), raw)
                self.assertEqual(routes[f"/ultrasound-player/{name}"]["sha256"], sha256(raw).hexdigest())

            (package / "probe-steering.js").unlink()
            missing_routes = self.root / "missing-routes.json"
            with self.assertRaisesRegex(ValueError, r"Missing artifact file: .*probe-steering\.js"):
                discovery.prepare_discovery(self.root, self.viewer, self.root / "missing-player", missing_routes)
            self.assertFalse(missing_routes.exists())

    def former_active_slot(self, *, duplicate_owner=False):
        self.seed_frozen_package()
        catalog = self.package / "catalog.json"
        prior = discovery.read(catalog)
        del prior["retainedGeometry"]
        for tour in prior["tours"]:
            tour["meshSha256"] = {"context": self.digest}
        self.write(catalog, prior)
        receipt = self.package / "receipt.json"
        claims = discovery.read(receipt)
        claims["catalog"] = discovery.identity(catalog)
        if duplicate_owner:
            other = self.package / "other.zip"
            with ZipFile(other, "a") as archive:
                discovery.member(archive, self.member, self.payload)
            claims["packs"]["other"] = discovery.identity(other)
        self.write(receipt, claims)

    def test_first_retirement_locates_the_exact_previous_pack(self):
        self.former_active_slot()
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        self.assertEqual(
            discovery.read(fresh / "catalog.json")["retainedGeometry"], {self.digest: "owner"}
        )
        with ZipFile(fresh / "owner.zip") as archive:
            self.assertEqual(archive.read(self.member), self.payload)
        self.assertEqual(
            discovery.identity(fresh / "owner.zip"), discovery.identity(self.package / "owner.zip")
        )

    def test_changed_frame_keeps_new_pack_and_retains_geometry(self):
        self.former_active_slot()
        changed = self.assembled / "sweeps/owner/media/scan-12.webp"
        changed.write_bytes(b"changed frame")
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        with ZipFile(fresh / "owner.zip") as archive:
            self.assertEqual(archive.read(self.member), self.payload)
            self.assertEqual(archive.read("media/scan-12.webp"), changed.read_bytes())

    def test_first_retirement_rejects_ambiguous_prior_pack(self):
        self.former_active_slot(duplicate_owner=True)
        with self.assertRaisesRegex(ValueError, "Expected one prior owning sweep pack"):
            discovery.freeze(self.root, self.assembled, self.root / "fresh")

    def test_omitted_declaration_cannot_hide_a_live_reader(self):
        self.seed_frozen_package()
        catalog = self.package / "catalog.json"
        self.write(catalog, {"tours": self.tours, "references": {}})
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            discovery.freeze(self.root, self.assembled, self.root / "fresh")
        receipt = self.package / "receipt.json"
        self.write(receipt, {**discovery.read(receipt), "catalog": discovery.identity(catalog)})
        with self.assertRaisesRegex(ValueError, "Missing retained discovery geometry"):
            discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)
        with self.assertRaisesRegex(ValueError, "Expected one prior owning sweep pack"):
            discovery.freeze(self.root, self.assembled, self.root / "fresh")

    def test_wrong_existing_pack_rejected_by_freeze_and_prepare(self):
        self.seed_frozen_package(claimed_owner="other")
        with self.assertRaisesRegex(ValueError, "missing from other"):
            discovery.freeze(self.root, self.assembled, self.root / "fresh")
        with self.assertRaisesRegex(ValueError, "missing from other"):
            discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)

    def test_same_length_corrupt_member_rejected_even_with_valid_pack_receipt(self):
        bad = b"x" + self.payload[1:]
        self.seed_frozen_package(payload=bad)
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            discovery.freeze(self.root, self.assembled, self.root / "fresh")
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)

    def test_current_metadata_rejects_unused_entry_and_fresh_freeze_drops_it(self):
        self.seed_frozen_package()
        self.set_worked_reader(False)
        with self.assertRaisesRegex(ValueError, "missing exact worked reader"):
            discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        self.assertNotIn("retainedGeometry", discovery.read(fresh / "catalog.json"))
        with ZipFile(fresh / "owner.zip") as pack:
            self.assertNotIn(self.member, pack.namelist())

    def test_current_metadata_rejects_duplicate_active_entry_and_fresh_freeze_drops_it(self):
        self.seed_frozen_package()
        self.tours[0]["meshPaths"] = {"context": self.member}
        self.tours[0]["meshSha256"] = {"context": self.digest}
        active = self.assembled / self.member
        active.parent.mkdir()
        active.write_bytes(self.payload)
        self.write_study_catalog()
        with self.assertRaisesRegex(ValueError, "already active"):
            discovery.retained_worked_geometry(
                self.root, {"retainedGeometry": {self.digest: "owner"}}, {"owner"}, {self.digest}
            )
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        self.assertNotIn("retainedGeometry", discovery.read(fresh / "catalog.json"))
        with ZipFile(fresh / "owner.zip") as pack:
            self.assertEqual(pack.read(self.member), self.payload)


    def test_native_worked_reader_reuses_verified_owner_after_last_active_pin(self):
        self.former_active_slot()
        owner_path = self.root / "models/native/old.mesh"
        owner_path.parent.mkdir(parents=True)
        owner_path.write_bytes(self.payload)
        self.enterContext(patch.object(
            discovery.AssetRegistry,
            "load",
            return_value=SimpleNamespace(iter_exports=lambda: [
                (None, None, SimpleNamespace(
                    format="mesh", qualified_poses=None, path=owner_path.relative_to(self.root).as_posix(),
                    sha256=self.digest, bytes=len(self.payload),
                )),
            ]),
        ))
        fresh = self.root / "fresh"
        discovery.freeze(self.root, self.assembled, fresh)
        self.assertNotIn("retainedGeometry", discovery.read(fresh / "catalog.json"))
        with ZipFile(fresh / "owner.zip") as pack:
            self.assertNotIn(self.member, pack.namelist())
        self.package.rename(self.root / "prior")
        fresh.rename(self.package)
        discovery.prepare_discovery(self.root, self.viewer, self.player, self.routes)
        self.assertEqual((self.player / self.member).read_bytes(), self.payload)
        route = discovery.read(self.routes)[f"/ultrasound-player/{self.member}"]
        self.assertEqual(route["packOwner"], "independent")
        owner_path.write_bytes(b"x" + self.payload[1:])
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            discovery.prepare_discovery(self.root, self.viewer, self.root / "bad-player", self.routes)
