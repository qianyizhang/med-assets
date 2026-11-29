# s1233 hepatic-vein confluence

Trace the right hepatic vein to its own caval entry and follow the middle and left hepatic veins through their shared trunk into the upper inferior vena cava. The junction and peripheral branches represent one common anatomical variant documented by [Fang and colleagues in 200 three-dimensional CT studies](https://pubmed.ncbi.nlm.nih.gov/21976007/). The hepatic-vein Doppler chapter opens on the authored confluence. The `ivc-long` chapters in the abdominal survey and limited pancreatic visit open on the sagittal CT exterior. Switch to the authored junction to locate the entries at the upper end of the cava. The worked scan and Doppler exercise have their own acquisition recipe. The model supplies no patient-specific venous segmentation, flow, lumen patency or calibre measurements.

## Design and registration

The [AssetKit record](asset.record.json) pins two native s1233 context exports, the [liver r02](../liver_s1233/README.md) and the [abdominal IVC r01](../ivc_s1233/README.md). They share the original 265 × 265 × 401 grid, with right, anterior and superior axes and 1.5 mm spacing. The companion uses the original voxel-to-RAS-mm placement. Alpha or a cutaway of the liver reveals the veins, while the complete IVC is best viewed separately because its upper surface overlaps the local junction cuff.

The [field recipe](rebuild.py) uses actual axial sections of the abdominal IVC between voxel levels 240.0 and 270.15. Both ends are teaching cuts, capped for a watertight export. Independently tapered, curved paths merge into this cuff as a single envelope. The right side has a separate ostium. The middle and left veins join just ahead of their common caval entry. The [Blender recipe](blender_recipe.py) reduces the sampled surface to 7,400 triangles and reads the exported bytes back for inspection. The geometry report checks winding, shell count, Euler characteristic, degeneracy, screened nonadjacent triangle contact, and source-envelope containment. Peripheral courses stay within the liver envelope. At the two modeled ostia, a small part of the exterior bridges the gap between the CT-derived liver and IVC surfaces.

## Replay

Use Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Pillow 11.3.0 for witness rendering, and Blender 5.2.3 LTS RC (`fab76e95306d`). Install the repository package in the replay environment and hydrate both governed source meshes. From the repository root, use a fresh output directory.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
python models/hepatic_veins_s1233/rebuild.py --blender "$BLENDER" \
  --output .artifacts/us-wave4a/hepatic-veins/replay --witnesses
```

Replay checks the source export digests and native grid against the two owner records, then checks the result against the package’s exact native export identity. It writes the packed mesh and `geometry.json`. With `--witnesses`, it also renders the packed mesh in neutral clay from anterior-oblique and superior views, plus a matched cutaway against the exact liver context. The cutaway projects both meshes in the same camera. It opens the foreground liver and layers the venous tree over the remaining context so the joins stay visible. Add `--apply` to install a successful explicit replay, or set `BLENDER` and run the AssetKit recipe entry point to rebuild the canonical export.

## Credits

The CT-derived exterior exports use the public [TotalSegmentator v2.0.1 data](https://zenodo.org/records/10047263) by Jakob Wasserthal and contributors at University Hospital Basel. See the [Workshop dataset and label-source notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
