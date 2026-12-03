# s1233 anterior torso fits

This is the historical per-sweep fit. Replay it at `ea73309e`. The current ten-window export uses the [shared abdominal recipe](../s1233-shared-r01/README.md).

These three exports preserve exterior probe seating and field direction at the saved portal vein, pancreas and aorta stops. Each fit uses the same BodyParts3D FJ2810 skin, native skeleton, s1233 CT and right ribs 6–10. The part is the whole skin envelope in native s1233 voxel coordinates. Each revision’s sweep field names the contact window that was fitted.

From the repository root, set `S1233_CASE` to the pinned case directory and `TORSO_REPLAY` to a fresh output directory. Choose `portal-vein`, `pancreas` or `aorta` for `SWEEP`. Use Blender build `fab76e95306d`.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  uv run --locked --python 3.12 \
    --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 --with pillow==11.3.0 \
    python models/skin/recipes/s1233-anterior-fits-r01/rebuild.py \
  --sweep "$SWEEP" --case "$S1233_CASE" --work "$TORSO_REPLAY" \
  --blender /Applications/Blender.app/Contents/MacOS/Blender
```

The [input ledger](inputs.json) binds the exact donor and registration inputs, original torso and worked alias, 49 poses and 98 scan and overlay images per sweep. The recipe reproduces the original fit, applies the skin owner’s protected [navigation contraction](../navigation-trial/README.md), and verifies the exact reduced mesh, native bounds, and 686 beam and anterior-axis rays per sweep. It preserves the separate [liver recipe and input ledger](../s1233-liver-fit-r01/README.md). The original torso meshes remain available for worked playback.

BodyParts3D © DBCLS, CC BY 4.0. [Attribution](../../exports/bp3d-envelope-r01/ATTRIBUTION.md) · [TotalSegmentator label-source notices](../../../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)
