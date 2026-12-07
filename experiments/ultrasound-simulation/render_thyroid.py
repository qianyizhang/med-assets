from pathlib import Path

from ultrasound_sim import load_scene, render, write_evaluation

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "thyroid-right-long-nodule"
CONFIG = HERE / "configs" / "thyroid-nodule-long.json"


def main() -> None:
    scene, probe, acquisition, seed = load_scene(CONFIG, load_mesh_geometry=True)
    result = render(scene, probe, acquisition, seed=seed)
    result.save(OUT)
    metrics = write_evaluation(OUT, seed=seed, scene=scene, probe=probe, acquisition=acquisition)
    if not all(metrics["checks"].values()):
        raise SystemExit(f"Benchmark checks failed: {metrics['checks']}")
    print(f"Rendered {OUT / 'bmode.png'}")
    print(f"Image SHA256: {metrics['image_sha256']}")
    print(f"Checks: {metrics['checks']}")


if __name__ == "__main__":
    main()
