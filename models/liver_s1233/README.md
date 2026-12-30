# s1233 liver surface

The [AssetKit record](asset.record.json) covers two maintained liver surfaces (`r02` and `right-renal-r01`) and one retained revision (`r01`). All three use the same s1233 265 × 265 × 401 voxel-index grid with 1.5 mm spacing and RAS axes. Each export pins the case and affine against the [case input record](../../assemblies/workshop-s1233/inputs.json). The [sweep recipe](../../experiments/ultrasound-sweep/abdomen-tracks.json) selects the active surface and samples the source CT and masks separately for its images.

| Revision | Use and design |
| --- | --- |
| r01 | Exact prior liver sweep surface. The worked portal-vein playback retains this revision and its exact digest route. The earlier lobe-orientation assessment covers the original teaching use. |
| r02 | Adopted Wave 2A exterior for identifying the broad right lobe, narrower left extension and inferior cleft at the saved s1233 acquisition. The gallbladder, inferior vena cava and portal-vein standalone sweeps pin r02 for their separately assessed 3D context tasks. [Wave 2A evidence](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-2a/liver/README.md) · [Gallbladder context](../../experiments/ultrasound-sweep/development/asset-reviews/hepatobiliary-context-wave-5a/reviews.json) · [IVC and portal-vein context](../../experiments/ultrasound-sweep/development/asset-reviews/liver-context-wave-5a/reviews.json) |
| right-renal-r01 | The right-kidney standalone sweep uses this [locally protected liver fit](recipes/right-renal-r01/README.md) for its exact saved static relation to the right renal upper pole. Generic liver coverage and continuous-tissue calipers remain held. |

## Replay

Use Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Pillow 11.3.0 from the [sweep replay environment](../../experiments/ultrasound-sweep/README.md#replay). Install the repository package in that environment and point `S1233_CASE` at the public case directory containing `segmentations/liver.nii.gz`. Use Blender 5.2.3 LTS RC (`fab76e95306d`) for r02. Run from the repository root and choose fresh outputs.

```sh
python models/liver_s1233/rebuild.py --case "$S1233_CASE" \
  --output .artifacts/liver-s1233-replay/r01.mesh

PYTHONPATH="$PWD/experiments/ultrasound-sweep${PYTHONPATH:+:$PYTHONPATH}" \
  python models/liver_s1233/rebuild.py --case "$S1233_CASE" --revision r02 \
  --blender /Applications/Blender.app/Contents/MacOS/Blender \
  --output .artifacts/liver-s1233-replay/r02.mesh \
  --dense-output .artifacts/liver-s1233-replay/r02-dense.npz

uv run assetkit show anatomy:s1233:liver-window
uv run assetkit impact anatomy:s1233:liver-window@r01:liver
```

The default command checks the original r01 identity. With `S1233_CASE` set, that replay also runs through `uv run assetkit build anatomy:s1233:liver-window r01 --apply`. The r02 command checks the same pinned mask and affine, applies adaptive 3D signed-distance smoothing on a 0.75 mm working grid, then uses Blender's quadric collapse before packing positions back into the original voxel coordinates. The local cleft kernel and narrow channel windows preserve the observed contour. The recipe bridges one thin passage at a recorded source location to produce a single closed shell for exterior orientation. Both recipes verify the exported SHA-256 and byte count before installing a new copy.

## Provenance and limits

Credit Jakob Wasserthal, the TotalSegmentator contributors, and University Hospital Basel for the [TotalSegmentator v2.0.1 dataset](https://zenodo.org/records/10047263). Retain the [dataset and label-source notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md). These surfaces are interpretations of the same s1233 exterior label. The narrow channels have uncertain anatomical identity in this mask. The model supports exterior orientation. Hepatic-vein junctions, channel patency and clinical caliper placement require separate evidence.
