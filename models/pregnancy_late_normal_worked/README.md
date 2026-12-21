# Normal 32-week worked biometry surfaces

The [late-normal Worked visit](../../lessons/ultrasound-anatomy/visits/pregnancy-late-normal/README.md) uses eight fitted ports. The [AssetKit record](asset.record.json) pins the exact source, replay, geometry and 1.5 mm maternal RAS scene unit. Fetal-local points map once through the orthonormalized frozen late-stage axes to maternal origin `[0, 39, 135] mm`.

The local head and abdominal surfaces preserve the saved ellipse axes. In the measurement plane, the closed contours measure 292 mm and 284 mm. The saved hip-to-knee line determines the closed 63 mm femoral cylinder. The governed cavum, falx, thalami, stomach and umbilical vein retain separate positions in the case-specific AP and lateral fits. The unchanged native uterus, cavity, fetal exterior and HRA-derived placenta remain separately governed.

The fitted outer surfaces support the saved synthetic measurement planes. Their shape away from those planes provides schematic orientation. The repository records no clinical or whole-organ qualification for these exports.

## Replay

Use the pinned Python 3.12 ultrasound environment with NumPy 2.2.6, SciPy 1.16.1 and Trimesh 5.2.0. Choose a fresh output directory.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_late_normal_worked/rebuild.py "$FRESH_MODEL_OUTPUT"
```

## Wave 2 placement audit

Keep all eight `r01` ports. The five indexed intracranial and abdominal landmarks match their donors with affine scales of 0.9724–1.0458 and at most 0.000008 mm maximum affine residual. The best proper rigid fits leave 0.20–1.37 mm residuals. The head, abdomen and femur use separately built measurement surfaces.

## Volumetric geometry r02

The measured femur uses the projected anterior bow. The calvarium preserves the original outer triangles and has matching intracranial tissue. The [r02 input record](volumetric-r02-inputs.json) pins the r01 source geometry and the 1.5 mm scene scale. The revised forms are schematic away from the saved planes.

Run the [shared recipe](../pregnancy_mid_biometry_worked/recipes/volumetric_biometry.py) with the input record and a fresh output directory. Use Python 3.12 with the versions in the input record and the project packages importable. The r02 ports are provisional for the local PoC. The established Worked visit continues to use its issued r01 geometry.
