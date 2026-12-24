# AAA indeterminate screening overlay

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

At saved frame 14, the registered proximal and mid stations show AP spans of 23.7 mm and 19.4 mm. Both distal approaches leave the distal infrarenal aorta and bifurcation unevaluable. The report withholds the distal AP diameter and full-aorta maximum. If the aorta mesh is unavailable, the report withholds the two visible spans too.

| Saved chapter | Native reference | Contour p95 | Maximum AP endpoint error |
| --- | --- | --- | --- |
| Proximal aorta | s1233 standalone screening station 12, placed on the fitted torso | 0.38 mm | 0.28 mm |
| Mid aorta | s1233 standalone screening station 30, placed on the fitted torso | 0.33 mm | 0.27 mm |
| Anterior distal attempt | Pretrial contact and path, native distal gas barrier | 0.55 mm | Withheld |
| Left lateral distal repeat | Pretrial contact and path, same distal target | 0.48 mm | Withheld |

The direct s1233 aorta mask comparison checks the four saved unshadowed contours and both visible calipers independently of the AssetKit geometry. The native CT and gut labels reproduce the registered gas crop byte for byte. Across the two 29-frame distal sweeps, zero native target pixels are exposed. The original poses expose 692 anterior and 730 lateral target pixels at frame 14. The two visible sweeps are clear of the same gas barrier across all their frames. The pretrial gas echoes are about 95 mm apart in source space. The acoustic-phenomenon exception is proposed for the two distal chapters.

## Replay

Use the exact s1233 case, frozen Wave 5B packed manifest and portable player, and the retained [vascular pretrial bundle](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-5c/pretrial.md). Run from the repository root with Node and Python 3.12.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 --with pillow==11.3.0 python \
  experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-indeterminate/reference.py \
  "$S1233_CASE" "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" \
  "$WAVE_5C_PRETRIAL" "$WAVE_5C_BATCH_BUNDLE"
```

The recipe updates [visit.json](visit.json) and writes `aaa-indeterminate/ct-accuracy.json`, `aaa-indeterminate/runtime-cuts.json`, and the exact pretrial shadow witness and media into the supplied batch bundle. The native comparison gate is 1.5 mm for bidirectional contour p95 and for each caliper endpoint. The overlay declaration supplies the saved frame, mesh failure and distal hidden-pixel probes for browser verification.
