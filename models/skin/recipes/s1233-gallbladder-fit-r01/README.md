# s1233 gallbladder root torso

This is the historical per-sweep fit. Replay it at `ea73309e`. The current ten-window export uses the [shared abdominal recipe](../s1233-shared-r01/README.md).

This whole-skin variant preserves the static external probe seat and field direction at gallbladder frames 12 and 48. The stock root fitter aligns the FJ2810 BodyParts3D skin to the registered skeleton and s1233 right ribs 6–10, then fits the local anterior CT surface. The native voxel grid is shared with the case and the fit belongs to the gallbladder sweep.

Run from the repository root. Set `S1233_CASE` to the pinned case folder and `TORSO_REPLAY` to a fresh output directory. Use Blender build `fab76e95306d`.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  uv run --locked --python 3.12 \
    --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 --with pillow==11.3.0 \
    python models/skin/recipes/s1233-gallbladder-fit-r01/rebuild.py \
  --case "$S1233_CASE" --work "$TORSO_REPLAY" \
  --blender /Applications/Blender.app/Contents/MacOS/Blender
```

The [input ledger](inputs.json) pins both atlas donors, the native CT and masks, and all 49 poses and 98 modeled images. The recipe rebuilds the original mesh and applies the skin owner’s [protected contraction](../s1233-liver-fit-r01/reduce.py), then verifies the exact reduced bytes, native bounds and 343 saved probe aperture rays. The original worked root torso still comes from its verified discovery ZIP.

BodyParts3D © DBCLS, CC BY 4.0. [Attribution](../../exports/bp3d-envelope-r01/ATTRIBUTION.md) · [TotalSegmentator label-source notices](../../../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)
