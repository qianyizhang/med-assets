# Renal collecting system and bladder filling states

Open the right renal companion to follow the authored dilated pelvis into the upper, midzone and lower calyces. Hide the kidney exterior to see where those branches meet. The transverse chapter opens in superior view, where the branches overlap at the pelvis. The prevoid and postvoid lateral chapters use the same shape and camera to show persistent dilation. The paired bladder chapters compare prevoid and postvoid shapes at a shared camera scale. In the sagittal bladder chapter, follow the prevoid dome down to the neck. Open the worked scan to inspect the posterior wall.

| Revision | Exports | Geometry and frame |
| --- | --- | --- |
| `renal-r01` | `dilated-collecting-system` | The companion reuses the [governed right kidney exterior](../kidney_right_s1233/asset.record.json) in the original s1233 265 × 265 × 401 index grid with 1.5 mm spacing. The authored inner shape is the fluid-space silhouette. Its distal taper ends within the external shell near the medial hilar recess. |
| `bladder-r01` | `bladder-prevoid`, `bladder-postvoid` | Both meshes are authored female-atlas derivatives in local millimetres with right-handed RAS axes. The HRA GLB imports to Blender Z-up metres. The recipe converts `(x, y, z)` to `(-x, -y, z)` in millimetres relative to the donor neck patch's bounding-box centre. Both states share that origin. |

The renal exterior locates the poles and hilum. It carries no separate cortex thickness or medullary layer. The internal lumen silhouette is authored teaching pathology, with illustrative proportions and a subset of calyceal branches. The bladder uses the governed HRA dome, base, trigone and neck patch coordinates as shape references. The recipe closes their open seams with a solid exterior envelope, fairs their ridge and deforms the body away from the shared neck to represent the two authored filling states. The HRA baseline's fill state is unknown. The two subjects have separate coordinate frames. The companion supports orientation and comparison. B-mode findings, obstruction level, ureteral patency, residual volume, calipers and wall-layer assessment are outside the mesh-backed task.

## Replay and inspect

Use Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Blender 5.2.3 LTS RC (`fab76e95306d`). Hydrate the [s1233 kidney](../kidney_right_s1233/README.md) and the [HRA bladder](../bladder/exports/pelvic-base-r01/README.md) in their repository locations. Run from the repository root with a fresh work directory.

```sh
python3.12 models/renal_obstruction_s1233/rebuild.py \
  --blender /Applications/Blender.app/Contents/MacOS/Blender \
  --work .artifacts/us-wave4a/renal/replay \
  --witnesses
```

The collecting-system recipe places curved variable-radius branches in the kidney's RAS frame and blends the junctions in field space before Blender reduction and packing to the original grid. The bladder recipe reduces each of the authored states after smooth atlas-envelope fairing. Replay verifies the upstream and output identities. `geometry.json` records checks on each packed export for positive closed volume, connected manifold topology, consistent winding, face area and triangle crossings. The renal overlap and signed distance checks sample the collecting surface against the exact exterior. The bladder exterior volumes quantify the difference between the authored shapes for replay checks.

The optional neutral-clay and section renders clean-import the packed exports. The renal cutaway clips the exterior only for the witness and uses blue-grey to locate the authored fluid space. The bladder sections clip the exterior in the same local sagittal plane and retain the same framing across both states.

## Sources

- The [s1233 right kidney](../kidney_right_s1233/asset.record.json) derives from the TotalSegmentator v2.0.1 kidney label by Jakob Wasserthal and contributors, University Hospital Basel. [Retained attribution and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
- The [HRA United Female v1.10](../bladder/ATTRIBUTION.md) bladder is by Kristen Browne and Heidi Schlehlein under CC BY 4.0. The two teaching states close the source patches and author a change in filling.
- The relationships between major and minor calyces and the renal pelvis follow the [NCI urinary system diagram](https://seer.cancer.gov/tools/ssm/ssm2000/urinary.pdf).
