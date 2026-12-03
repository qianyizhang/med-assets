"""Protect exact bilateral native thyroid placement with ordinary source pins."""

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

    def test_only_the_qualified_standalone_neck_routes_share_this_export(self):
        registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
        graph = DeliveryGraph.load(ROOT, registry=registry, include_legacy_adapters=False)
        routes = ("thyroid-left", "thyroid-right", "carotid-left", "carotid-right")
        expected = ("anatomy:bp3d:skin", "s1127-shared-r01", "torso")
        resolved = registry.resolve_export(*expected)
        assert resolved is not None
        asset, _, export = resolved
        assert export.frame is not None
        fit = dict(slot="torso", case="s1127", registration="native", exterior="fitted-atlas")
        for route in routes:
            family = route.split("-")[0]
            consumer = graph.get(f"ultrasound:sweep:{family}-tracks:{route}")
            assert consumer is not None
            pin = next(pin for pin in consumer.pins if pin.requirement_id == "part:torso")
            self.assertEqual((pin.asset_id, pin.revision_id, pin.export_id), expected)
            check_sweep_mesh_fit(ROOT, asset, export, sweep=route, **fit)
        for forged_scope in [routes[:2], routes[2:], (routes[0], routes[2]), (*routes, "liver")]:
            forged = export.frame.model_copy(update={"sweeps": forged_scope})
            with self.assertRaisesRegex(AssetKitError, "exact qualified neck fit scope"):
                check_sweep_mesh_fit(
                    ROOT,
                    asset,
                    export.model_copy(update={"frame": forged}),
                    sweep=forged_scope[0],
                    **fit,
                )
        with self.assertRaisesRegex(AssetKitError, "scoped to that sweep"):
            check_sweep_mesh_fit(ROOT, asset, export, sweep="liver", **fit)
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

    def test_unqualified_revision_cannot_claim_all_four_saved_neck_windows(self):
        registry = AssetRegistry.discover(ROOT)
        resolved = registry.resolve_export("anatomy:bp3d:skin", "s1127-shared-r01", "torso")
        assert resolved is not None
        owner, _, shared = resolved
        other = shared.model_copy(update={"path": "models/skin/exports/unqualified/torso.mesh"})
        with self.assertRaisesRegex(AssetKitError, "exact qualified neck fit scope"):
            check_sweep_mesh_fit(
                ROOT,
                owner,
                other,
                sweep="thyroid-right",
                slot="torso",
                case="s1127",
                registration="native",
                exterior="fitted-atlas",
            )
