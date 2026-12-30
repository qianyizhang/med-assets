# s1127 right mid-lobe teaching nodule

Open either dedicated thyroid-nodule view. The superior survey opens on the gland above the lesion, and the right longitudinal survey shows the smooth nodule within the whole lobe. In transverse view the smooth right mid-lobe nodule is deeper than it is wide. The longitudinal view shows its long axis. Select **Comparison · irregular margin and punctate foci** to inspect the earlier variant at the same camera scale. The worked exercise supplies the ultrasound appearance, calipers and feature score.

The [smooth-nodule recipe](worked_nodule.py) places an ellipsoid with the worked section dimensions (8 mm transverse, 11 mm AP and 14 mm longitudinal) inside the same governed right lobe. The teaching shape uses the two author-defined sections from the [thyroid-nodule case](../../experiments/ultrasound-sweep/cases/organs/cases.json). It has one closed component and about 1.2 mm minimum sampled clearance inside the lobe. The smooth state uses the shared r04 thyroid exterior and `worked-r01/worked-nodule.mesh`.

| Surface | Teaching use | Triangles |
| --- | --- | ---: |
| Shared `thyroid-lobe-shell` | The exact [bilateral r04 exterior and isthmus](../thyroid_s1127/asset.record.json), shown translucent for right-lobe orientation | 5,900 |
| `tr5-nodule` | Authored solid right mid-lobe lesion with irregular lobulations, recessed margins and short spicules | 5,120 |
| `echogenic-foci` | Seven authored punctate solids embedded at different depths in the lesion | 2,240 |

In the comparison state, toggle the exterior and foci to inspect the lesion’s margin in oblique view. The foci use illustrative color and scale. The geometry describes spatial relationships and carries no acoustic, clinical measurement, biopsy, or malignancy claim.

## Provenance and frame

The [AssetKit record](asset.record.json) pins the exact [`anatomy:s1127:thyroid@r04:thyroid` donor](../thyroid_s1127/README.md), including its voxel grid and unchanged 1.5 mm RAS mapping. The authored reference center is `(20.2, 162.5, 267.3)` RAS mm, inside the subject’s right anatomical lobe. The governed normal exterior supplies location and clearance. It supplies no patient-specific lesion or foci.

Thyroid label attribution goes to TotalSegmentator v2.0.1, Jakob Wasserthal and contributors at the University Hospital Basel, under CC BY 4.0. [Source release](https://zenodo.org/records/10047263) · [Workshop label-source notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)

## Replay and inspect

Run with hydrated r04 donor bytes and Blender 5.2.3 LTS Release Candidate (`fab76e95306d`). Replay into two fresh directories. Compare each result with the checked-in payload and its counterpart from the other run. The witness command reimports and verifies the delivered packed meshes, then restores matched cameras for the clay and illustrative color views.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
package=models/thyroid_nodule_s1127
work=.artifacts/us-wave4a/thyroid
for replay in replay-a replay-b; do
  "$blender" --background --factory-startup --python-exit-code 1 \
    --python "$package/rebuild.py" -- --output "$work/$replay" || exit
  for mesh in "$package"/exports/r01/*.mesh; do
    cmp "$mesh" "$work/$replay/${mesh##*/}" || exit
  done
  cmp models/thyroid_s1127/exports/r04/thyroid_gland.mesh \
    "$work/$replay/thyroid-lobe-shell.mesh" || exit
done
"$blender" --background --factory-startup --python-exit-code 1 \
  --python "$package/witness.py" -- --output "$work/witness"
```

For the smooth state, run the same Blender command with `--python "$package/worked_nodule.py" -- --output "$work/worked-replay"` and compare `worked-nodule.mesh` with `exports/worked-r01/worked-nodule.mesh`. The 2,208-triangle export occupies 39,776 bytes. The recipe checks containment, topology and both section spans on reimport. Run `witness.py` with `--worked --output "$work/worked-witness"` to inspect both sections and the neutral-clay views.

For the irregular comparison, the axial section through the authored center measures about 10.7 mm AP × 7.4 mm transverse in the mesh, with a ratio of 1.44. The sagittal section spans about 13.2 mm craniocaudally. These are replay diagnostics. The decoded meshes meet the one exterior, one nodule, and seven foci closed-component expectations, with consistent winding, nondegenerate faces and no intersections detected. Measured minimum vertex-to-host distances are 1.62 mm for the lesion and 1.15 mm for the foci. The render recipe shows an open thyroid envelope and capped cut faces of the lesion and foci. The exported meshes remain closed.
