# AAA pretrial · native registered acquisition

The pilot covers the transverse and longitudinal sac views and two limited distal attempts. All four saved chapters open at frame 14. The ordinary AAA tours keep their schematic measurements and remaining chapters.

- The positive pilot uses the governed s1233 authored wall, lumen and mural thrombus. The source anatomy is a teaching variant. An independent survey of the legacy transverse probe path places the largest authored AP chord at its source frame 22. The pilot retimes this pose to saved frame 14. Its registered exterior measures about 40.7 mm AP and 43.9 mm transverse in the same view. The legacy schematic reads 43 mm AP by 46 mm transverse. The second plane rotates around the same AP line and reproduces the same external-wall endpoints.
- The long-axis color probe at frame 7 steers the beam within the same physical plane. It uses a gate and tangent independently sampled from the residual lumen and the shared color-only renderer. The saved diameter remains on frame 14. The pulse profile serves the modeled direction example.
- Both limited windows seat on the fitted skin and target the same distal axial neighborhood. The canonical s1233 bowel-gas mask fully blocks the independent aortic silhouette throughout each 29-frame sweep. The first occluding gas returns are separated by about 95 mm in source space. The corresponding legacy saved poses exposed the target and failed the native-mask check. The limited impression withholds distal AP and complete maximum.
- The positive route requires wall, mural and lumen. Either selected view withholds its measurement on missing required anatomy. The separate ordinary proximal and mid stations supply familiar unaffected playback.

The two pilot visits stay isolated from canonical playback. Their chapter-specific signal and gas effects are recorded for separate disposition in the Wave 5C decision.

## Replay

Pass the canonical Wave 5B packed manifest, its verified portable player root and a fresh local evidence bundle to the build script. Use the repository's Python 3.12 environment with NumPy, SciPy and Trimesh. The manifest pins the exact legacy pose routes and material volumes.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with trimesh==5.2.0 python \
  experiments/ultrasound-sweep/worked_slicer/pretrial_visits/aaa-positive/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" "$PILOT_BUNDLE"
```

The recipe writes both compact declarations and the `aaa/positive-reference.json` and `aaa/indeterminate-reference.json` witnesses in the supplied bundle. Rerun the integrated pretrial browser checks after any change to the reference, renderer or declaration.

With the verified pilot served on loopback and the existing pinned Chromium and Playwright environment, replay the color-only probe and its saved-frame control.

```sh
node experiments/ultrasound-sweep/worked_slicer/pretrial_visits/aaa-positive/check_color.mjs \
  "$PILOT_ORIGIN" "$PILOT_BUNDLE/aaa/color-browser.json"
```
