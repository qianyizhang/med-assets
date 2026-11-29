# Infrarenal aneurysm and mural thrombus on the s1233 aortic trunk

Use the three parts to follow the patent channel through the widened sac and distinguish it from the posterior mural thrombus and the outer wall. The teaching model uses the [governed s1233 aorta screening export](../aorta/README.md) as its normal base. The authored lesion has its own [AssetKit record](asset.record.json) and keeps the exact s1233 CT voxel grid. Positive AAA chapter companions cover `sac-maximum` and `sac-long-axis`.

| Export | Geometry | Triangles |
| --- | --- | ---: |
| `aaa-outer-wall` | Fusiform exterior and continuous inner wall with editorial annular end rims | 7,680 |
| `aaa-lumen` | Anterior residual patent channel with planar editorial ends | 3,840 |
| `mural-thrombus` | Eccentric posterior crescent tapering to the end of the sac and meeting the wall and lumen at shared interfaces | 2,992 |

The sac shape, layered wall and thrombus are authored teaching pathology. They represent no s1233 lesion. The s1233 source supplies the normal trunk placement and transverse outlines. The aortic branches, tissue character, acquired wall dimensions and flow lie outside this model. The [worked cases](../../experiments/ultrasound-sweep/cases/vascular/README.md) supply the separately modeled calipers and Doppler observations.

## Replay and review evidence

The recipe slices the exact upstream screening mesh, lightly fairs its radial sections and preserves the trunk trajectory at the proximal and distal necks. It blends an asymmetric sac into the infrarenal portion and displaces the sac anteriorly. A common radial sampling grid defines the interfaces between the wall, lumen and thrombus. The transverse witness shows the posterior crescent and anterior residual channel. The oblique longitudinal section follows both necks.

Run from the repository root with hydrated Git LFS payloads and Blender 5.2.3 LTS RC (`fab76e95306d`). The first two commands create fresh outputs and check the three shipped identities. The optional witness commands require Pillow for the plate layout.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/aaa_thrombus_s1233/rebuild.py -- --work .artifacts/us-wave4a/aaa/replay-1
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/aaa_thrombus_s1233/rebuild.py -- --work .artifacts/us-wave4a/aaa/replay-2
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/aaa_thrombus_s1233/witness.py -- --output .artifacts/us-wave4a/aaa/plates
python3.12 models/aaa_thrombus_s1233/section_plate.py .artifacts/us-wave4a/aaa/plates
```

Each `geometry.json` receipt records the exact source and packed exports, winding, minimum face area, connectivity and nonadjacent triangle intersection checks on the clean reimport. Both fresh replays reproduced the three exports byte for byte. Each part is one closed oriented manifold. The paired interface check found only contacts that share packed vertices. The authored wall had zero triangle overlaps with the retained aortic screening vertebral mesh. The nearest wall vertex was about 1.7 mm from that mesh. This check covers the retained exterior geometry and does not establish clearance against any other anatomical structure.

The normal aortic contour derives from Jakob Wasserthal and the TotalSegmentator v2.0.1 contributors at University Hospital Basel. See [source and attribution](../aorta/README.md) and the [Workshop source notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
