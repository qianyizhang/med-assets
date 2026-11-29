# s1127 right carotid bifurcation and authored plaque

Use the [registered exports](asset.record.json) to trace the right common carotid artery (CCA) into the enlarged internal carotid bulb (ICA) and the narrower external carotid branch (ECA). The normal bifurcation companion uses the exterior alone. The abnormal bifurcation and ICA companions reveal the focal plaque and the remaining channel inside the same exterior.

| Export and part | What it represents |
| --- | --- |
| `carotid-bifurcation` | A closed exterior envelope from the right CCA through the fork. The ICA flares before tapering and runs posterolateral to the ECA. |
| `vessel-lumen` | The continuous residual lumen through the CCA, ICA and ECA. The posterior-lateral ICA lesion locally changes the lumen boundary. |
| `carotid-plaque` | An eccentric, gently lobulated lesion along the outer side of the proximal ICA bulb. |

## Source and teaching scope

The [right CCA neck export](../carotid_right_s1127/README.md) supplies the retained trunk. The parts share its original 275 × 275 × 409 `s1127` voxel grid and right, anterior and superior axes at 1.5 mm spacing. The recipe retains donor contours below z = 390 and transitions to the authored bifurcation by z = 396.25. It crops the lower trunk at z = 378.6 and stops the branches at z = 408.35. The three capped ends are editorial cuts. The bilateral donor crops show common-carotid trunks. The left crop supplies no extra branch evidence for this right-sided companion.

The fork and lesion show one anatomical arrangement. The [angiographic comparison](https://pubmed.ncbi.nlm.nih.gov/2185866/) documents variation in branch positions. The [CTA morphometry study](https://pubmed.ncbi.nlm.nih.gov/26747497/) supplies context for the bulb flare and proximal plaque location. These studies inform the authored anatomy. The ICA and ECA courses, vessel inset, lumen and plaque are teaching geometry. Doppler flow, velocities, wall thickness, clinical calipers and stenosis grading belong to the worked acquisition and its evidence. The model supports 3D orientation and a qualitative view of eccentric lumen narrowing.

## Replay

Use Blender 5.2.3 LTS RC (`fab76e95306d`) and the [study Python environment](../../experiments/ultrasound-sweep/README.md#replay) with Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Pillow 11.3.0. Hydrate the right `neck.mesh` donor. From the repository root, choose fresh scratch directories.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
WORK=.artifacts/us-wave4a/carotid/replay
WITNESSES=.artifacts/us-wave4a/carotid/witnesses
python3.12 models/carotid_bifurcation_s1127/rebuild.py --blender "$BLENDER" --output "$WORK"
"$BLENDER" --background --factory-startup --threads 4 --python-exit-code 1 \
  --python models/carotid_bifurcation_s1127/witness.py -- --output "$WITNESSES"
python3.12 models/carotid_bifurcation_s1127/sections.py --output "$WITNESSES"
```

[The field recipe](rebuild.py) intersects the donor in transverse planes, blends its contours into two independently curving branches, shapes the focal plaque and carves the remaining channel. The [Blender stage](blender_recipe.py) reduces the meshes and checks the exact packed exports for watertightness, winding, surface intersections and part containment. The geometry receipt includes matched donor contours and section loop counts at the CCA, bulb and unaffected distal branches. The witness commands use verified package mesh bytes. They produce a same-scale donor/candidate clay view, posterior clay, longitudinal cutaway and matched transverse sections. The cutaway removes the foreground exterior for inspection while keeping the interior surfaces intact.

Add `--apply` to install an explicitly replayed export set. AssetKit can also run the recipe with `BLENDER` in the environment. Replay rejects any difference from the registered output hashes.

The donor comes from the public [TotalSegmentator v2.0.1 case](https://zenodo.org/records/10047263) by Jakob Wasserthal and contributors at University Hospital Basel, CC BY 4.0. Retain the [Workshop label-source notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
