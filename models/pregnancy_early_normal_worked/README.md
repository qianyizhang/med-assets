# Seven-week normal worked surfaces

The [normal early pregnancy visit](../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-normal/README.md) uses six surfaces in the authored maternal frame. The calibrated embryo and internal cardiac interface reuse the exact governed seven-week donor meshes. Both apply the worked sampler’s inverse superior-axis scale of `1 / 1.07` about `z = 1.35 mm`. The unchanged axis preserves the saved crown and rump landmarks in their original sagittal plane.

Each ovarian exterior and its two internal follicles reproduce the corresponding fields from the same worked case. The volumes are schematic. The two sides remain separate, and each follicle port carries two disjoint closed components. The ovary and follicle ports provide landmarks of the modeled adnexal window. The actual acquired example remains a separate case.

[AssetKit](asset.record.json) pins the sources, six exports and physical scale. The positive axes point right, anterior and superior. Each scene unit is 1.5 mm. All six meshes are watertight with consistent winding. The heart port supplies the static surface for the procedural trace in the opt-in visit.

## Replay

Run from the repository root with Python 3.12, NumPy 2.2.6, SciPy 1.16.1 and Trimesh 5.2.0, plus the repository ultrasound build environment. Use a fresh output directory.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_early_normal_worked/rebuild.py "$DESTINATION"
```

The recipe checks input and output bytes against the asset record. The [visit replay](../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-normal/README.md#replay) measures the cuts and endpoints against separately sampled fields.
