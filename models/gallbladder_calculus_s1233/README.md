# s1233 gallbladder with a mobile teaching calculus

Use the cutaway to distinguish the gallbladder wall from its lumen and compare the two positions of the same stone in the [worked biliary visit](../../experiments/ultrasound-sweep/cases/organs/cases.json). The supine and roll chapters offer both positions. The transverse chapter opens on the supine stone at the neck. The neck is toward the patient's medial and posterior side. The authored supine snapshot places the calculus on the posterior side near the neck. The authored left lateral decubitus snapshot places it farther into the body, against the locally left-dependent side.

| r01 export | Representation | Triangles |
| --- | --- | ---: |
| `gallbladder-wall` | Exterior retained from s1233 with an illustrative inner wall and superior teaching window | 2,664 |
| `gallbladder-lumen` | Separately selectable, inset lumen envelope | 1,936 |
| `calculus-supine` | Faceted calculus seated toward posterior in the proximal body | 1,936 |
| `calculus-decubitus` | The same calculus rotated and seated toward the patient's left in the body | 1,936 |

The normal [governed s1233 gallbladder r01](../gallbladder_s1233/README.md) supplies the external shape and the original 1.5 mm voxel-index frame. The recipe welds a near-coincident cluster within 0.001 mm and retains the remaining donor exterior around the opening. It creates the cavity by a nominal 1.25 mm offset with a smaller offset near thin regions. The continuous cut rim joins the inner and outer surfaces into one closed wall. A separate display inset prevents coincident wall and lumen surfaces.

The normal donor is fixed across both poses. Global gravity-only searches on that fixed exterior place both states at its posterior-medial end. The worked chapter instead shows an authored shift away from the neck. The recipe selects an explicit regional station for each snapshot, then finds clearance to the local dependent lumen in RAS coordinates. The two centers are about 19 mm apart in this teaching model. Wall thickness, lumen and the stone are authored internal anatomy or teaching pathology. The cutaway covers spatial orientation and position comparison. It carries no duct junction, patient-specific stone motion, ultrasound shadow or caliper evidence. The linked worked exercise owns the acoustic and measurement examples. [SoR and BMUS practice guidance, section 5.2.3](https://www.sor.org/getmedia/b447643c-923f-47f1-a392-14d84a422b0f/2023-SoR-and-BMUS-guidelines-8th-Ed) · [CT study of positional variation](https://pubmed.ncbi.nlm.nih.gov/36103429/)

## Rebuild and inspect

Use the hydrated [donor mesh](../gallbladder_s1233/exports/r01/gallbladder.mesh) and Blender 5.2.3 LTS Release Candidate (`fab76e95306d`) with its bundled Python and NumPy. Run from the repository root and use fresh destination names.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
package=models/gallbladder_calculus_s1233
scratch=.artifacts/us-wave4a/gallbladder
for run in compare-a compare-b; do
  "$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python "$package/rebuild.py" -- --output "$scratch/$run"
done
for part in gallbladder-wall gallbladder-lumen calculus-supine calculus-decubitus; do
  cmp "$scratch/compare-a/$part.mesh" "$scratch/compare-b/$part.mesh" &&
    cmp "$scratch/compare-a/$part.mesh" "$package/exports/r01/$part.mesh"
done
"$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$package/witness.py" -- --output "$scratch/inspection"
```

Each replay verifies the exact donor, written export pins, face winding, topology, clearance and intersections after decoding the packed output. The receipt gives triangle counts, clearances, section direction and stone placements. The matched renders compare the donor and wall in neutral clay from the reverse angle and show the opened wall, both stone placements and a side view. The superior section gives the clearest view of both stone positions.

## Source and terms

The normal donor is based on the public TotalSegmentator v2.0.1 s1233 gallbladder label, Jakob Wasserthal and contributors, University Hospital Basel, CC BY 4.0. The separate [older s1233 teaching cutaway](../gallbladder/asset.record.json) informed the selective opening only. The package derives its geometry from the governed r01 mesh. [Source release](https://zenodo.org/records/10047263) · [Workshop license notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md) · [Owner record](asset.record.json)
