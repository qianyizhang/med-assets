# Left retroareolar simple cyst

This authored 12 × 10 × 8 mm closed envelope belongs to the [worked left breast case](../../lessons/ultrasound-anatomy/visits/breast-retroareolar-cyst/README.md). The model sits behind the left 12 o’clock surface site. It supplies an anechoic-volume boundary for the two modeled sections. The background signal, posterior enhancement, and assumed mammographic and Doppler findings belong to the visit. The geometry has no patient-specific or clinical qualification.

The [AssetKit record](asset.record.json) pins the HRA native-focused female torso, left papillary landmarks, and bilateral breast fat envelope in the original 1.5 mm scene units. The target surface point lies 10 mm superior to the left papillary apex. The cyst center lies 17 mm along the common inward beam from this site. A closed 1,280-triangle ellipsoid is oriented with independent orthogonal radial and antiradial sections. The 23,072-byte export retains exact asset provenance and uses the native right, anterior and superior axes.

The focused torso retains the displayed left exterior. The modeled 16 mm aperture is seated with a 0.12–3.70 mm coupling gap across both 25-frame sweeps. Independent raw HRA-skin probes found at most 0.068 mm difference from the fitted exterior at the saved and end frames. The 294 sampled cyst-envelope points stayed at least 4.19 mm inside the exact left fat envelope along the native anterior–posterior test rays. The source envelope stays pose-only because its full boundary has open edges. The lesion itself is a closed outward convex shell.

Replay in the pinned [sweep Python environment](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/README.md) with Trimesh 5.2.0 and the hydrated model exports. Choose a fresh output directory.

```sh
PYTHONPATH=experiments/ultrasound-sweep uv run --with numpy==2.2.6 --with Pillow==11.3.0 \
  --with scipy==1.16.1 --with scikit-image==0.25.2 --with trimesh==5.2.0 \
  python models/breast_cyst_hra/rebuild.py --output "$FRESH_OUTPUT"
cmp "$FRESH_OUTPUT/cyst.mesh" models/breast_cyst_hra/exports/r01/cyst.mesh
```

HRA female skin v1.3 is credited to Kristen Browne and Heidi Schlehlein under CC BY 4.0. The governed breast derivatives retain their [native atlas attribution](../breasts_hra/exports/source-candidate-02/ATTRIBUTION.md).
