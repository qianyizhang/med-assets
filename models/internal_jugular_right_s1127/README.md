# Native s1127 right internal jugular display

Use this exact export to distinguish the right venous neighbor from the right common carotid and thyroid in the transverse carotid window. At the artery-centered longitudinal stop, identify the neighboring region at the margin of the displayed field. Only those static orientation observations are reviewed. Continuity outside the traced region, flow, compressibility, vascular diagnosis and caliber are beyond the teaching task.

The source is the s1127 contrast CT from TotalSegmentator v2.0.1. Nine reviewed axial seed locations trace the visible contrast column on native slices 375–408. The separately labeled right common carotid supplies the arterial exclusion and the right brachiocephalic label supplies inferior proximity evidence. The displayed vein therefore has a traced source. The segmentation collection provides no separate jugular mask for this export. The 1.5 mm native RAS grid, original 0.5 level set and neck display window `371 ≤ z < 407` are exact. The display boundary intentionally omits the final traced source slices. Keep the [Workshop source credits and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).

## Replay

Use the pinned ultrasound study Python, NumPy, SciPy and scikit-image environment. Point `S1127_CASE` to the pinned contrast CT and labels, then run from the repository root:

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  python models/internal_jugular_right_s1127/rebuild.py \
  --case "$S1127_CASE" --work .artifacts/s1127-right-jugular-replay
```

Use a fresh output directory. The replay checks the case grid, source identities, native trace, contrast evidence, artery exclusion and the original packing recipe. The exact mesh binds to `carotid-right / internal_jugular_vein_right`. The source section overlay and worked reader keep their existing inputs.
