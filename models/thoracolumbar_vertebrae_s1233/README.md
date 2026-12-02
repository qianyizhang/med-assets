# Native s1233 thoracolumbar screening context

The `vertebrae` export is the retained posterior landmark in the aortic-screening sweep. At frames 12, 30 and 48, trace the posterior reference behind the aorta and cava. The export is the original T12–L5 mask union, cropped to the historical display window. It carries one selectable union with three small source-contour pieces. Individual vertebral level identification, spinal measurements and pathology are outside the teaching scope. Source section overlays and the modeled aortic AP chords keep their existing inputs.

## Replay

Use the pinned ultrasound study Python, NumPy, SciPy and scikit-image environment. `S1233_CASE` contains the six named TotalSegmentator v2.0.1 masks. The recipe verifies their compressed identities, combines them and uses the retained cropped 1.5 mm native-grid contour and packer. Keep the [Workshop source credits and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep" \
  python models/thoracolumbar_vertebrae_s1233/rebuild.py \
  --case "$S1233_CASE" --work .artifacts/s1233-screening-spine-replay
```

The supplied work path must be fresh. The output reproduces the same exact packed mesh used by the standalone sweep and the 20 existing AAA chapters.
