import numpy as np

from ultrasound_sim import (
    Acquisition,
    Probe,
    load_scene,
    render,
    thyroid_nodule_scene,
)
from ultrasound_sim.evaluation import evaluate_thyroid_nodule


def test_render_is_reproducible_for_same_seed():
    args = (thyroid_nodule_scene(), Probe(), Acquisition())
    first, second = render(*args, seed=17), render(*args, seed=17)
    assert np.array_equal(first.bmode, second.bmode)
    assert np.array_equal(first.segmentation, second.segmentation)
    assert np.array_equal(first.envelope, second.envelope)


def test_different_seed_changes_speckle_not_anatomy():
    args = (thyroid_nodule_scene(), Probe(), Acquisition())
    first, second = render(*args, seed=17), render(*args, seed=18)
    assert np.array_equal(first.segmentation, second.segmentation)
    assert not np.array_equal(first.bmode, second.bmode)


def test_selected_view_contains_muscle_thyroid_and_nodule():
    result = render(thyroid_nodule_scene(), Probe(), Acquisition(), seed=42)
    assert np.count_nonzero(result.segmentation == 3) > 1000
    assert np.count_nonzero(result.segmentation == 4) > 1000
    assert np.count_nonzero(result.segmentation == 5) > 100


def test_benchmark_smoke_checks_pass():
    report = evaluate_thyroid_nodule(42)
    assert all(report["checks"].values())


def test_unsupported_probe_fails_loudly():
    with np.testing.assert_raises(ValueError):
        render(thyroid_nodule_scene(), Probe(kind="convex"), Acquisition())


def test_checked_in_scene_config_loads_with_pose_and_fov():
    from pathlib import Path

    config = (
        Path(__file__).parents[3]
        / "experiments/ultrasound-simulation/configs/thyroid-nodule-long.json"
    )
    scene, probe, acquisition, seed = load_scene(config)
    assert scene.case_id == "thyroid-nodule"
    assert probe.kind == "linear"
    assert probe.center_frequency_mhz == 12.0
    assert acquisition.plane_x_mm == 20.2
    assert acquisition.lateral_center_z_mm == 267.3
    assert acquisition.width_mm == 48.0
    assert acquisition.depth_mm == 40.0
    assert seed == 42


def test_gain_change_affects_display_brightness():
    scene = thyroid_nodule_scene()
    baseline = render(scene, Probe(), Acquisition(gain_db=0.0), seed=42)
    boosted = render(scene, Probe(), Acquisition(gain_db=6.0), seed=42)
    assert float(boosted.bmode.mean()) > float(baseline.bmode.mean())


def test_display_export_has_scanner_chrome(tmp_path):
    from PIL import Image

    result = render(thyroid_nodule_scene(), Probe(), Acquisition(), seed=42)
    result.save(tmp_path)
    display = Image.open(tmp_path / "display.png")
    assert display.size == (900, 700)
    assert (tmp_path / "bmode.png").is_file()


def test_nodule_is_hypoechoic_and_thyroid_is_more_echogenic_than_muscle():
    result = render(thyroid_nodule_scene(), Probe(), Acquisition(), seed=42)
    nodule = result.bmode[result.segmentation == 5]
    thyroid = result.bmode[result.segmentation == 4]
    muscle = result.bmode[result.segmentation == 3]
    assert nodule.mean() < thyroid.mean()
    assert thyroid.mean() > muscle.mean()
