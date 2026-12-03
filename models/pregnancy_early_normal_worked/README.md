# Seven-week normal worked surfaces

The [normal early pregnancy visit](../../lessons/ultrasound-anatomy/visits/pregnancy-early-normal/README.md) uses six surfaces in the authored maternal frame. The calibrated embryo and internal cardiac interface reuse the exact governed seven-week donor meshes. Both apply the worked sampler’s inverse superior-axis scale of `1 / 1.07` about `z = 1.35 mm`. The unchanged axis preserves the saved crown and rump landmarks in their original sagittal plane.

Each ovarian exterior and its two internal follicles reproduce the corresponding fields from the same worked case. The volumes are schematic. The two sides remain separate, and each follicle port carries two disjoint closed components. The ovary and follicle ports provide landmarks of the modeled adnexal window. The actual acquired example remains a separate case.

[AssetKit](asset.record.json) pins the sources, four exports and physical scale. The positive axes point right, anterior and superior. Each scene unit is 1.5 mm. All six placed surfaces are watertight with consistent winding. The heart port supplies the static surface for the procedural trace in the opt-in visit.

## Replay

Run from the repository root with Python 3.12, NumPy 2.2.6, SciPy 1.16.1 and Trimesh 5.2.0, plus the repository ultrasound build environment. Use a fresh output directory.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_early_normal_worked/rebuild.py "$DESTINATION"
```

The recipe checks input and output bytes against the asset record and reproduces the exact historical right ovary and follicle meshes using the original right-side field centres. The [visit replay](../../lessons/ultrasound-anatomy/visits/pregnancy-early-normal/README.md#replay) measures the cuts and endpoints against separately sampled fields.

## Wave 2 placement audit

Retain `r01:embryo` and `r01:cardiac-region` for the saved dating and M-mode acquisitions. Their governed donor fits have the same oriented faces and recover an axial scale of 0.93458, with less than 0.000001 mm maximum affine residual. Proper rigid placement misses by 0.357 and 0.073 mm respectively.

The right ovarian and follicle bindings reuse their left source geometry with a 52-scene-unit translation along maternal +X (78 mm). The placed right-side labels and two follicle components are preserved. All indexed faces retain winding. The maximum physical vertex departure is 0.000003 mm for the ovary and below 0.000001 mm for the follicles. The original right-side payloads are reproducible with the recipe above.
