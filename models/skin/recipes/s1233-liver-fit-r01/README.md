# s1233 liver sweep exterior

This is the historical per-sweep fit. Replay it at `ea73309e`. The current ten-window export uses the [shared abdominal recipe](../s1233-shared-r01/README.md).

This export preserves the external probe seating at the two saved liver sweep stops. It uses the same BodyParts3D FJ2810 skin, native skeleton, s1233 CT and right ribs 6–10 as the original fit. The exterior is an atlas interpretation fitted around the case’s contact window. The [input ledger](inputs.json) identifies the exact donors, original torso, pose sequence and all 98 retained scan and overlay images.

From the repository root, set `S1233_CASE` to the pinned case directory and `LIVER_REPLAY` to a fresh output directory. The command loads the repository’s AssetKit package and the scientific dependencies into the same Python environment. Use Blender build `fab76e95306d`.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  uv run --locked --python 3.12 \
    --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 --with pillow==11.3.0 \
    python models/skin/recipes/s1233-liver-fit-r01/rebuild.py \
  --case "$S1233_CASE" --work "$LIVER_REPLAY" \
  --blender /Applications/Blender.app/Contents/MacOS/Blender
```

The recipe rebuilds the original fit and saved poses, then uses the skin owner’s existing six-pass [navigation contraction](../navigation-trial/README.md). It locks the contact patch, protected atlas anatomy and fit extents. It verifies the exact final SHA-256, triangle count and all 343 protected probe rays. See the [registered port](../../asset.record.json) and the [scoped teaching evidence](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/liver-torso-wave-5a/reviews.json). The worked player retains the original fitted mesh bytes.

BodyParts3D © DBCLS, CC BY 4.0. [Attribution](../../exports/bp3d-envelope-r01/ATTRIBUTION.md) · [TotalSegmentator label-source notices](../../../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)
