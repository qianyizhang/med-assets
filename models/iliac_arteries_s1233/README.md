# Native s1233 screening iliac context

Use the two separately selectable iliac exports to orient the inferior context below the standalone screening sweep. At the frame 48 above-bifurcation stop, identify the left and right display segments relative to the end of the modeled aortic trunk. The left and right meshes retain the existing cropped 1.5 mm voxel grid and patient-sided RAS positions. Their source labels end below the aortic source mask. The saved planes, including frame 48, have no sampled iliac mask. The isolated segments establish no continuous bifurcation or iliac caliper, and the worked AAA visits have their own authored lumen and wall geometry.

| Export | Source label |
| --- | --- |
| `iliac-artery-left` | `iliac_artery_left.nii.gz` |
| `iliac-artery-right` | `iliac_artery_right.nii.gz` |

## Replay

Run in the pinned ultrasound study Python, NumPy, SciPy and scikit-image environment. `S1233_CASE` contains the two named TotalSegmentator v2.0.1 masks. The replay verifies each mask by its own digest and applies the existing display crop and voxel contour. Retain the [Workshop credits and source terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  python models/iliac_arteries_s1233/rebuild.py \
  --case "$S1233_CASE" --work .artifacts/s1233-screening-iliac-replay
```

Use a fresh work directory. `--side left` or `--side right` limits the replay to that source and exact export.
