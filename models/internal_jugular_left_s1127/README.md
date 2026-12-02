# Native s1127 left internal jugular display

Use this provisional export to identify the left internal jugular vein beside the left common carotid and thyroid in the Wave 5B `thyroid-normal` pilot. Its placement uses the native s1127 RAS voxel grid and requires no scene transform beyond unit conversion. The mesh bounds the traced contrast column. The ends close the display for slicing. Flow, compressibility, wall thickness, clinical caliber and anatomy beyond the traced span need separate evidence.

The source is the TotalSegmentator v2.0.1 s1127 contrast CT. Nine native axial seeds follow the distinct left column through slices 377–408. Ray boundaries follow the local CT signal. The independently labeled left common carotid supplies the arterial exclusion and the left brachiocephalic label locates the inferior join. The source collection has no separate left jugular mask. The right-jugular recipe supplies the shared level-set extraction and display window of `371 ≤ z < 407`, so the last two traced slices sit beyond the display window. Keep the [Workshop source credits and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).

## Replay

Use the [pinned ultrasound study environment](../../experiments/ultrasound-sweep/README.md#replay) with the [project Python dependencies](../../pyproject.toml) available to the same interpreter. The shared vessel builder imports AssetKit. Set `S1127_CASE` to the identified contrast CT and labels, then run from the repository root with a fresh output directory.

```sh
PYTHONPATH="$PWD/src:$PWD/lib:$PWD/experiments/ultrasound-sweep${PYTHONPATH:+:$PYTHONPATH}" \
  python models/internal_jugular_left_s1127/rebuild.py \
  --case "$S1127_CASE" --work .artifacts/s1127-left-jugular-replay
```

The recipe verifies the input digests and affine, native axial continuity and contrast, arterial separation, bounded level-set displacement, and a single outward closed mesh. It writes the packed export and an `evidence.json` receipt. The packed bytes must match the [owner record](asset.record.json).
