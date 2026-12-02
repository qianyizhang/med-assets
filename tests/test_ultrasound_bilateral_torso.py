"""Protect exact bilateral native thyroid placement with ordinary source pins."""

import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from assetkit.delivery import DeliveryGraph
from assetkit.errors import AssetKitError
from assetkit.registry import AssetRegistry, CoordinateFrame, VoxelGrid
from assetkit.ultrasound import check_sweep_mesh_fit

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/ultrasound-sweep"


class BilateralThyroidTorsoTests(unittest.TestCase):
    def test_plural_voxel_scope_is_exact_and_exclusive(self):
        frame = {"convention": "voxel-index", "units": "voxel", "slot": "torso"}
        left, right = "thyroid-left", "thyroid-right"
        routes = CoordinateFrame.model_validate(frame | {"sweeps": [left, right]})
        for item in (left, right):
            routes.require_voxel_sweep(item)
        with self.assertRaisesRegex(AssetKitError, "scoped to that sweep"):
            routes.require_voxel_sweep("carotid-right")
        unilateral = CoordinateFrame.model_validate(frame | {"sweep": left})
        unilateral.require_voxel_sweep(left)
        with self.assertRaisesRegex(AssetKitError, "scoped to that sweep"):
            unilateral.require_voxel_sweep(right)
        for invalid in (
            {"sweeps": []},
            {"sweeps": [left]},
            {"sweeps": [left, left]},
            {"sweeps": [left, ""]},
            {"sweeps": [left, right], "sweep": left},
            {"sweeps": [left, right], "convention": "ct-ras-mm"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                CoordinateFrame.model_validate(frame | invalid)

    def test_shared_pin_cannot_place_in_carotid_or_another_slot(self):
        registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
        graph = DeliveryGraph.load(ROOT, registry=registry, include_legacy_adapters=False)
        exact = set()
        for route in ("thyroid-left", "thyroid-right"):
            consumer = graph.get(f"ultrasound:sweep:thyroid-tracks:{route}")
            self.assertIsNotNone(consumer)
            assert consumer is not None
            pin = next(pin for pin in consumer.pins if pin.requirement_id == "part:torso")
            exact.add((pin.asset_id, pin.revision_id, pin.export_id))
        self.assertEqual(len(exact), 1)
        resolved = registry.resolve_export(*exact.pop())
        assert resolved is not None
        asset, _, export = resolved
        assert export.frame is not None
        tracks = json.loads((STUDY / "carotid-tracks.json").read_bytes())
        same_case = tracks["common"]["case"]
        fit = dict(slot="torso", case=same_case, registration="native", exterior="fitted-atlas")
        for track in tracks["sweeps"]:
            route = track["id"]
            with (
                self.subTest(route=route),
                self.assertRaisesRegex(AssetKitError, "scoped to that sweep"),
            ):
                check_sweep_mesh_fit(ROOT, asset, export, sweep=route, **fit)
            forged = export.frame.model_copy(update={"sweeps": ("thyroid-left", route)})
            with (
                self.subTest(forged=route),
                self.assertRaisesRegex(AssetKitError, "exact bilateral thyroid fit scope"),
            ):
                check_sweep_mesh_fit(
                    ROOT, asset, export.model_copy(update={"frame": forged}), sweep=route, **fit
                )
        for kwargs, error in (
            (fit | {"slot": "thyroid_gland"}, "exact slot"),
            (fit | {"case": "s1233"}, "exact native s1233"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(AssetKitError, error):
                check_sweep_mesh_fit(ROOT, asset, export, sweep="thyroid-right", **kwargs)
        assert export.voxel_grid is not None
        altered = export.voxel_grid.to_dict()
        altered["rasMmFromVoxel"][0][3] += 1.5
        wrong_grid = export.model_copy(update={"voxel_grid": VoxelGrid.model_validate(altered)})
        with self.assertRaisesRegex(AssetKitError, "exact native s1127 voxel coordinates"):
            check_sweep_mesh_fit(ROOT, asset, wrong_grid, sweep="thyroid-right", **fit)


class BilateralCarotidTorsoTests(unittest.TestCase):
    def test_carotid_reuses_one_body_with_disjoint_same_case_scope(self):
        registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
        graph = DeliveryGraph.load(ROOT, registry=registry, include_legacy_adapters=False)
        routes = ("carotid-left", "carotid-right")
        pins = set()
        for route in routes:
            consumer = graph.get(f"ultrasound:sweep:carotid-tracks:{route}")
            assert consumer is not None
            pin = next(pin for pin in consumer.pins if pin.requirement_id == "part:torso")
            pins.add((pin.asset_id, pin.revision_id, pin.export_id))
        self.assertEqual(pins, {("anatomy:bp3d:skin", "s1127-carotid-fit-r01", "torso")})
        resolved = registry.resolve_export(*pins.pop())
        assert resolved is not None
        owner, _, export = resolved
        assert export.frame is not None
        self.assertEqual(
            export.sha256, "ddf4f05c22a59125973c3a497eda51706d617b8bdc4b6ea1637df7fec8356621"
        )
        fit = dict(slot="torso", case="s1127", registration="native", exterior="fitted-atlas")
        for route in routes:
            check_sweep_mesh_fit(ROOT, owner, export, sweep=route, **fit)
        thyroid = ("thyroid-left", "thyroid-right")
        for route in thyroid:
            with (
                self.subTest(route=route),
                self.assertRaisesRegex(AssetKitError, "scoped to that sweep"),
            ):
                check_sweep_mesh_fit(ROOT, owner, export, sweep=route, **fit)
        for scope in ((routes[0], thyroid[0]), (*routes, *thyroid)):
            forged = export.frame.model_copy(update={"sweeps": scope})
            with (
                self.subTest(scope=scope),
                self.assertRaisesRegex(AssetKitError, "exact bilateral"),
            ):
                check_sweep_mesh_fit(
                    ROOT, owner, export.model_copy(update={"frame": forged}), sweep=routes[0], **fit
                )
