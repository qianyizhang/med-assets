# Right renal liver orientation fit

This exact s1233 export supports only the right-kidney standalone sweep. Use the pinned native liver mask and r01 right-kidney body in the saved s1233 grid. The frozen F12 and F48 source contours guide the fit. The held whole-liver error is 7.65 mm beyond the renal band.

Run the following from the repository root using the sweep runtime and Blender 5.2.3. Choose a fresh output path.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep${PYTHONPATH:+:$PYTHONPATH}" \
  python3.12 models/liver_s1233/recipes/right-renal-r01/fit.py \
  --case "$S1233_CASE" --renal-context models/kidney_right_s1233/exports/r01/kidney-right.mesh \
  --blender /Applications/Blender.app/Contents/MacOS/Blender --output "$SCRATCH/liver.mesh"
```

Expected SHA-256 `dbc37a521596be69b95474308c2bdef400117b9d4a6f8b9ad61e2b6bdde014e0`, 756,032 bytes and 42,000 triangles.
