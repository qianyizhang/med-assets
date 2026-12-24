# 20-week pulmonary outflow for grazing views

This display export samples the exact authored [20-week pulmonary outflow field](../../experiments/ultrasound-sweep/gestational_anatomy.py) at 0.12 mm before topology-preserving reduction. The native maternal registration and 1.5 mm scene units match the [existing thorax models](../pregnancy_mid_ultrasound/README.md). The denser shell preserves a small oblique cut through the pulmonary outflow at frame 6 of the limited 3VT repeat. The coarser 2,000-triangle port misses the cut, and the modeled acoustic window still hides it.

The [asset record](asset.record.json) pins the recipe, source fields, existing display comparator, and new export identities. Use Python 3.12 with NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Trimesh 5.2.0, and PyMeshLab 2025.7.post1 from the sweep environment. Run from the repository root.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
uv run python models/pregnancy_mid_thorax_outflow/rebuild.py "$FRESH_EXPORT_DIRECTORY"
```

The recipe verifies source identities and packs a closed shell with consistent outward winding. The [Worked thorax comparison](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-thorax/README.md) tests raw registered contours and acoustic visibility independently. The export represents the modeled anatomic course and cross-sectional landmarks.

## Wave 2 placement audit

Keep `r01:pulmonary-outflow` as the 6,500-triangle Worked shell. The 2,000-triangle standalone source has no complete topology correspondence and misses the frame-6 grazing cut.
