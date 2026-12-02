# Native s1233 regional ribs

Use these model locators to find the rib arc around the probe in four same-case sweeps. Each file represents the whole named rib set for one sweep. All are packed in the unchanged s1233 1.5 mm voxel grid. The patient’s right and left follow the case affine into RAS millimetres.

| Export | Source masks | Saved task |
| --- | --- | --- |
| `gallbladder-right-6-10` | Right ribs 6–10 | At frames 12 and 48, relate the right costal arc to the probe, liver and gallbladder long and short axes. |
| `spleen-left-7-12` | Left ribs 7–12 | At frames 12 and 48, find the posterior left costal context around the splenic window and its neighboring left kidney. |
| `kidney-right-9-12` | Right ribs 9–12 | At frames 12 and 48, relate the lateral right costal context to the kidney and liver. The saved 103.3 mm outer chord crosses the hilar recess. Continuous-tissue measurement remains held. |
| `kidney-left-9-12` | Left ribs 9–12 | At frames 12 and 48, relate the left lateral costal context to the kidney and adjacent spleen. |

The meshes reproduce the visible costal context already shipped. The organ acquisition, tissue overlay, probe contact and source raster keep their existing owners. The regional sets support static orientation. Individual rib fracture assessment and acoustic shadow calibration are outside these tasks.

## Rebuild

Use the study's pinned Python, NumPy, SciPy and scikit-image environment. The case directory supplies the exact TotalSegmentator v2.0.1 masks. The gallbladder replays the original full-grid step-2 contour. The other three ports reuse the cropped step-1 abdomen contour. The writer and each source mask are pinned in the owner record, and the command checks each output's expected bytes.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  python models/ribs_s1233/rebuild.py --case "$S1233_CASE" \
  --work .artifacts/ribs-s1233-replay
```

Choose a fresh output directory. Use `--sweep` to select individual exports. TotalSegmentator v2.0.1 by Jakob Wasserthal, contributors and University Hospital Basel supplies the same-case mask data. Retain the [Workshop attribution and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
