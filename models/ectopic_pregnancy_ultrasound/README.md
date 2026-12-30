# Right tubal ectopic pregnancy · teaching orientation

Open the companion in the right-adnexal sweep or the extraovarian-sac view of the worked early abnormal pregnancy. Select the ovarian exterior, tube, gestational sac, or yolk sac. Use the lateral view to distinguish the ovarian exterior from the sac; hide the tube or gestational wall for a clearer look at the enclosed yolk sac.

## Source and interpretation

[r01](asset.record.json) uses the exact [native HRA ovaries and tube export](../ovaries/exports/hra-ovary-tubal-r01/README.md). The authored geometry shows the sac within a widened right ampulla and separate from the right ovary. The SRU first-trimester lexicon informs the extraovarian relationship and the contents of a tubal gestational sac. [SRU consensus lexicon](https://doi.org/10.1148/radiol.240122)

- The ovarian mesh keeps the original coarse contour and its pose relative to the donor tube. The recipe welds the coincident right isthmus and ampulla seams, widens a local segment toward the anterior, and reduces the tube to 6,500 triangles. The medial and distal rims close at native segment boundaries. The source infundibulum and fimbriae lie beyond the distal cut.
- The two authored shells follow the ampullary centerline. Each has a closed outer wall and a cavity-facing inner wall. Display colors identify the parts.
- The donor’s right ovary imports in Blender at negative X. The recipe applies a 180° turn around Blender Z, converts metres to millimetres, and subtracts the fixed origin `[60, −40, 64]` mm. The resulting axes are right, anterior, and superior. This common frame retains atlas placement and has no registration to the worked example.

The companion supports orientation. The worked exam supplies the sweep, acoustic appearance, saved 18 mm section measurement, and clinical interpretation.

HRA source anatomy by Kristen Browne and Heidi Schlehlein, HuBMAP, CC BY 4.0. The source-specific credits and license apply to the adapted geometry. [Attribution and exact inputs](../../sources/datasets/hra/ovary-tubal-context/ATTRIBUTION.md)

## Replay

Use Blender 5.2.3 LTS RC `fab76e95306d` and a hydrated HRA GLB. Run from the repository root with fresh output paths.

For byte comparisons, start with Blender’s default thread count. Two local runs with the commands below reproduced all four registered files. Forcing one or four threads changed the right tube’s face order while preserving all 3,250 vertex positions and 6,500 oriented triangles. Check the registered hashes before using a replay as an exact input.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/ectopic_pregnancy_ultrasound/rebuild.py \
  -- --output .artifacts/ectopic-replay-a
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/ectopic_pregnancy_ultrasound/rebuild.py \
  -- --output .artifacts/ectopic-replay-b
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/ectopic_pregnancy_ultrasound/witness.py \
  -- --meshes .artifacts/ectopic-replay-a --output .artifacts/ectopic-witnesses
```

Compare both runs with the exact [AssetKit pins](asset.record.json). Replay rejects a changed donor before export. The generated `geometry.json` records each part’s triangle topology, the sampled clearances, and interpart crossings. At the retained export, the sampled sac-to-ovary clearance is 8.6 mm, sac-to-tube clearance is 0.23 mm, and yolk-sac-to-inner-shell clearance is 0.43 mm. These values describe the teaching model’s own frame. The render receipt pins matched lateral clay, an oblique view, and two open-plane cutaways of the exact replayed meshes.
