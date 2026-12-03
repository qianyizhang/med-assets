# Registered right thyroid nodule visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Open the eight saved frame-12 chapters through the [Batch 1 opt-in overlay](../../../../experiments/ultrasound-sweep/worked_slicer/README.md). The smooth right mid-lobe lesion drives the primary scan and measurements. The two dedicated chapters retain their Wave 4 3D companion and same-scale irregular variant with seven illustrative foci. The saved report retains the smooth lesion's 14 × 8 × 11 mm dimensions and seven-point teaching finding.

## Saved acquisitions

| Chapter | Registered view | Saved measurement in mm, frozen → registered |
| --- | --- | --- |
| `thyroid-axial-superior` | Live oblique transverse field above the lesion, through both lobes and the centre of the isthmus | Right width 20.7 → 13.6, right AP 15 → 25.1, left width 19 → 16.0, left AP 14 → 13.6, isthmus AP 3 → 3.3 |
| `thyroid-right-long-nodule` | Live cut at the accepted pilot right-long CT pose. The smooth lesion and both lobe poles share the field. | Right length 48 → 40.0 |
| `thyroid-left-long` | Matched pilot left-long CT raster and registered gland | Left length 44 → 33.0 |
| `thyroid-nodule-trans` | Live mid-lesion transverse cut, centered on the authored lesion | Width 8 → 8.0, AP 11 → 11.0 |
| `thyroid-nodule-long` | Live craniocaudal cut, with the beam yawed 10° for a clear acoustic path | Length 14 → 14.0 |
| `thyroid-node` | Matched pilot right level III view | Node short axis 5 → 5.8 |
| `thyroid-node-left` | Matched pilot left level III cortex and fatty hilum | No caliper |
| `thyroid-node-central` | Matched pilot central survey with incidental smooth intrathyroidal lesion at one side | No caliper |

The frozen numbers came from illustrative plates. The superior width readings follow the plane's lateral axis. The beam follows the anteroposterior direction within about 5°. The oblique lateral axis allows the plane to pass 2.21 mm superior to the closest lesion surface while keeping the central isthmus in view. The field contains the entire saved r04 gland contour with a 1.96 mm minimum margin. The left transverse caliper uses the longest full CT chord with clear incoming rays. Both CT endpoints and both displayed shell endpoints sit outside the sampled clavicle and sternum barrier along that chord.

## Quantitative evidence

The superior CT contours passed the 1.5 mm p95 limit, with a worst result of 1.309 mm for the gland. Both endpoints of each caliper passed the separate 1.5 mm limit, with a worst result of 1.085 mm. The right-long and left-long gland and nodal references replay through their exact pilot poses and caliper lines. The new smooth-lesion section differs from the independent analytic ellipsoid by at most 0.038 mm across the live sections. Every dedicated authored endpoint differs by less than 0.001 mm. The 10° beam adjustment preserves the dedicated craniocaudal length and improves inferior endpoint visibility. [Native geometry and endpoint replay](../../../../.artifacts/wave-5b-bundles/batch-1/nodule/registered-replay/nodule-accuracy.json)

The contained smooth export uses 2,208 triangles. All 1,106 vertices lie inside the closed r04 donor. The nearest donor boundary among these vertices is 1.237 mm away. The longest lesion edge is 1.162 mm, which bounds the entire lesion shell inside the donor. All four nodule package ports verify against their recorded bytes. [Asset owner and recipe](../../../../models/thyroid_nodule_s1127/README.md) · [Port receipts](../../../../.artifacts/wave-5b-bundles/batch-1/nodule/assetkit-check-port.jsonl) · [Prior exact-export companion reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/thyroid-nodule-wave-4a/reviews.json)

## Replay

Use Python 3.12, Node 24 and the cached scientific dependencies below. The [visit declaration](visit.json) pins the Wave 5A seal, the frozen Worked receipt, all 11 pilot parts, material data, replayed reference and source bundle paths. The [pilot freeze](../../../../.artifacts/wave-5b-trial/right-long-consult/frozen-inputs-with-right-long.json) pins the s1127 CT and masks, native coordinate grid and pilot evidence. Retrieve the public TotalSegmentator v2.0.1 s1127 case through the [sweep replay instructions](../../../../experiments/ultrasound-sweep/README.md#replay). When the original absolute source path is unavailable, set `S1127_CASE` to the directory containing `ct.nii.gz` and `segmentations/`. The reader still checks each volume's SHA-256, shape and affine.

From the repository root, set `FRESH_OUTPUT` to a new directory and run:

```sh
PYTHONPATH=experiments/ultrasound-sweep uv run \
  --with numpy==2.2.6 --with Pillow==11.3.0 --with scipy==1.16.1 \
  --with scikit-image==0.25.2 --with trimesh==5.2.0 python \
  experiments/ultrasound-sweep/worked_slicer/visits/thyroid-nodule/reference.py \
  --frozen .artifacts/wave-5b-trial/right-long-consult/frozen-inputs-with-right-long.json \
  --reference .artifacts/wave-5b-bundles/batch-1/nodule/pin-gen-r2/nodule-reference.json \
  --output "$FRESH_OUTPUT"
```

The reference SHA-256 is `b3fbedf086faba5789c740c909079fa96bfd9de73e91f19bce2c914ad2c0c03f`. The replay first rebuilds the reference from the independent CT and analytic inputs, then compares it to the pinned bytes. Omit `--reference` to reproduce those bytes from a fresh output. The existing companion scenes remain pinned through the seal. The Chapter bindings and review scope are retained in the [Wave 5B campaign record](../../../../records/campaigns/ultrasound-refinement/wave-5b/README.md).

## Strap muscle exception

The lead approved the strap-muscle diffuse-interface exception for these eight saved chapters. Diffuse neck tissue contributes native material signal. The independently verified lesion contrast compares the nodule with adjacent thyroid. The [Batch 1 decision](../../../../records/campaigns/ultrasound-refinement/wave-5b/batch-1.md#lead-decision) names the approved uses and their scope.
