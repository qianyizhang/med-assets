# s1233 spleen and kidney flank torso fits

This is the historical per-sweep fit. Replay it at `ea73309e`. The current ten-window export uses the [shared abdominal recipe](../s1233-shared-r01/README.md).

These three BodyParts3D skin variants retain the exterior probe seating and field orientation at the two saved stops for the spleen, left kidney and right kidney. The stock recipe moves the shoulders back and out, then fits the selected flank window using the case CT and the registered atlas. Each mesh is the whole `skin` part in the native s1233 voxel grid, scoped to its exact sweep. The [input ledger](inputs.json) binds both atlas donors, the CT and right ribs 6–10, the saved poses and images, and the original torso and worked alias for each sweep.

Run from the repository root. Set `S1233_CASE` to the pinned case directory and `TORSO_REPLAY` to a fresh output directory. Set `SWEEP` to `spleen`, `kidney-left` or `kidney-right`. Use Blender build `fab76e95306d`.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  uv run --locked --python 3.12 \
    --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 --with pillow==11.3.0 \
    python models/skin/recipes/s1233-flank-fits-r01/rebuild.py \
  --sweep "$SWEEP" --case "$S1233_CASE" --work "$TORSO_REPLAY" \
  --blender /Applications/Blender.app/Contents/MacOS/Blender
```

The replay applies the skin owner’s [protected contraction](../s1233-liver-fit-r01/reduce.py) and verifies the exact export, native bounds and 343 first hits from the saved probe beams. In both kidney sweeps, it also checks 343 rays along the local lateral axis. The same fixed-axis rays in the posterolateral spleen view first hit a distant shell, recorded separately from probe contact. The existing worked playback keeps the original meshes through their verified ZIP members.

BodyParts3D © DBCLS, CC BY 4.0. [Attribution](../../exports/bp3d-envelope-r01/ATTRIBUTION.md) · [TotalSegmentator label-source notices](../../../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)
