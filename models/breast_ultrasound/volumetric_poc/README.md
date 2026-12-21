# Left fibroglandular mantle

The [provisional export](asset.record.json) supplies the mantle for the left axillary assembly. It uses native RAS coordinates at 1.5 mm per packed scene unit. The issued breast lesson keeps its original geometry.

The [pinned native lobes and focused fat](gland-inputs.json) constrain the fit. The recipe reflects the donors before fitting, reflects the result back and reverses winding at each reflection. Replay produces a closed surface of 6,476 triangles. The fit still requires independent review.

Run from the repository root with Python 3.12, NumPy 2.5.5, SciPy 1.18.1 and Pillow 13.0.0, with the project packages importable. Supply an unused output directory.

```sh
package=models/breast_ultrasound/volumetric_poc
python "$package/rebuild_gland.py" "$FRESH_GLAND_OUTPUT"
cmp "$package/exports/gland-r01/left-gland.mesh" "$FRESH_GLAND_OUTPUT/left-gland.mesh"
```
