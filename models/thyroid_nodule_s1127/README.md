# s1127 right mid-lobe teaching nodule

Compare the nodule’s irregular margin along two orthogonal views, then identify the punctate foci inside it. The companion serves `thyroid-nodule-trans` and `thyroid-nodule-long` in the `thyroid-nodule` worked visit. The 3D model shows a feature variant with an irregular margin and punctate foci. The worked ultrasound uses a smooth margin without foci, with its own measurements and feature scoring.

| r01 export | Teaching use | Triangles |
| --- | --- | ---: |
| `thyroid-lobe-shell` | The exact bilateral r04 exterior and isthmus, shown translucent for right-lobe orientation | 5,900 |
| `tr5-nodule` | Authored solid right mid-lobe lesion with irregular lobulations, recessed margins and short spicules | 5,120 |
| `echogenic-foci` | Seven authored punctate solids embedded at different depths in the lesion | 2,240 |

Begin in axial view to see anterior-posterior depth against transverse width. The sagittal view shows craniocaudal extent. In oblique view, toggle the exterior and foci to inspect the lesion’s margin. The foci use illustrative color and scale. The geometry describes spatial relationships and carries no acoustic, clinical measurement, biopsy, or malignancy claim.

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
done
"$blender" --background --factory-startup --python-exit-code 1 \
  --python "$package/witness.py" -- --output "$work/witness"
```

The axial section through the authored center measures about 10.7 mm AP × 7.4 mm transverse in the mesh, with a ratio of 1.44. The sagittal section spans about 13.2 mm craniocaudally. These are replay diagnostics. The decoded meshes meet the one exterior, one nodule, and seven foci closed-component expectations, with consistent winding, nondegenerate faces and no intersections detected. Measured minimum vertex-to-host distances are 1.62 mm for the lesion and 1.15 mm for the foci. The render recipe shows an open thyroid envelope and capped cut faces of the lesion and foci. The exported meshes remain closed.
