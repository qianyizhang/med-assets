# Shared s1233 abdominal exterior

One BodyParts3D skin export covers the ten abdominal and aortic sweeps in the native s1233 grid. The arms use the existing open-flank placement. The gallbladder retains its rib-surface registration as an input to the shared fit. The other windows use the existing CT shell and rib-mask registration. The recipe blends their fitted surfaces in donor coordinates and protects the Worked aortic repeat and iliac views.

The packed export has 146,762 triangles and 2,651,036 bytes. All ten center-ray maxima are below 0.507 mm. Compare the seven incoming rays at all 49 frames before and after contraction, including the previously protected fixed-axis checks. The maximum change must stay within 0.05 mm. Check saved B-mode and section media on the unchanged acquisitions.

Run from the repository root in the s1233 scientific environment. [Input identities and tool versions](inputs.json)

```sh
PYTHONPATH=src:experiments/ultrasound-sweep python models/skin/recipes/s1233-shared-r01/rebuild.py \
  --case "$S1233_CASE" --blender "$BLENDER" --work "$FRESH_OUTPUT"
```
