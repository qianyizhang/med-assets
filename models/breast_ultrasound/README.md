# Right breast ultrasound teaching surfaces

Use the right breast layer survey at frame 12 to locate the modeled fibroglandular mantle between the superficial fat and the deeper chest-wall layers. Use the focused subareolar route at frame 48 to locate the surface papilla relative to the modeled region behind it. The atlas-derived sweeps and the worked chapters are separate acquisitions. Clinical density assessment, lesion detection, duct patency and contour measurements require other evidence.

The package derives its source anatomy from [the existing HRA breast owner](../breasts_hra/asset.record.json). The exact HRA breast GLB and separate v1.3 female skin supply the native fat, lobule and nipple landmarks. The survey applies its existing supine profile. The focused route keeps the separate atlas-native placement and modeled papillary base. The atlas-to-sweep transform preserves right, anterior and superior axes at 1.5 mm per stored unit. See the [fixed acquisition and inputs](reference.json) and [HRA credits](../breasts_hra/exports/source-candidate-02/ATTRIBUTION.md). The female skin is credited to Kristen Browne and Heidi Schlehlein under CC BY 4.0.

## Geometry evidence

| Port | Result |
|---|---|
| `fibroglandular-zone` | The recipe fairs the paired mantle outline and rounds the wall transition. The interior heightfield and the gross anterior/posterior placement remain recognizable. The closed outward shell uses 5,200 triangles and 93,632 bytes. The worst sampled 3D distance to the fixed authored mantle is 1.26 mm in either direction. The maximum departure from the dense faired contour is 0.56 px across 24 turning views at 3 px/mm. The saved frame 12 contour differs by up to 0.79 mm in the native image plane. |
| `nipple` | The focused display retains the HRA-derived right papilla and its modeled base. On the left, a short seam closes the two existing atlas rims for display. The two closed outward shells use 8,000 triangles and 144,056 bytes. The 24-view contour differs from the dense closed reference by 0.35 px. The maximum sampled 3D discrepancy from the previous export is 0.76 mm, at the left display closure. At focused frame 48, the native image-plane contour differs by up to 0.013 mm. |
| `breast-fat` | One native fat envelope serves both routes. The survey applies the supine pose. Across the two routes, the 24-view outline departure is at most 0.75 px and the four saved cuts move less than 0.00003 mm. The closed Worked derivatives pass all ten saved stations with a worst contour departure of 0.467 mm. [Replay the fat envelope](recipes/fat-envelope/README.md). |
| `areola` | Locate the surface ring beside the survey probe at frame 12 and the exposed crescent on the focused route at frame 48. The focused frame 12 shows modeled surface seating. The shared focused export preserves the bilateral landmarks. [Original areola comparison](recipes/areola-adaptive/README.md). |
| `mammary-lobes` | Locate the lobe mass relative to the upper field at frame 12 and inside the fat mantle at frame 48 of the survey. The focused views locate the lobules behind the papilla. [Replay the shared native mesh and both exact historical lobe displays](recipes/lobes-protected-r01/README.md). |
| Ducts | Two route-specific trials replaced intersecting terminal surfaces with a local 0.10 mm exterior union. The original large branches and the nipple landmarks constrain this display. Each trial has 44 outward closed shells, 8,000 triangles, zero detected self-intersecting faces and a worst sampled 3D discrepancy of 0.40 mm. The full turning boundary differs from the dense reference by 6.15 px on both trials. Small gaps appear or disappear where projected ducts overlap. Both 8,000-triangle trials remain held. The surface union provides no evidence of lumen continuity. |

The [geometry receipt](evidence/measurements.json) records the two exact clean replays, the candidate topology checks, the bidirectional sampled distances and the full boundary failures. The matching acquisition scans and overlays come from the existing breast builder. The cleaner display uses the same pose and tissue-sampling logic.

The Wave 3A follow-up duct trials preserved closure and branch placement within the 8,000-triangle cap. Their best frozen outline departures were 4.51 px for the survey and 2.25 px for the focused view against the 1.0 px limit. The historical 10,438- and 11,478-triangle comparisons are retained with the Wave 3A trial records. The 8,000-triangle ports remain held. [Wave 3A trial results](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-3a/delivery.json)

## Wave 5A standalone displays

The survey and focused routes share one 149,800-face native torso, the native areola, mammary lobes and breast fat. The survey poses the shared exports at load time and keeps its open survey papilla. The axilla uses the same torso with a weighted right-arm pose. The [shared torso recipe](recipes/torso-shared-r01/rebuild.py) builds the mesh and its vertex-indexed weights. [RGC-007](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) records the contact and saved-view evidence.

The two current duct exports use 12,000 triangles each. Astra High qualified locating the modeled duct beside the gland in the survey at frame 12 and the modeled branch beneath the right papilla in the focused route at frame 48. Their outline departure is below 1 px in each of 24 frozen directions. Off-grid projections reach 4.93 px where separate envelopes overlap. The evidence covers the named saved orientations. Free rotation, branch-to-branch continuity, lumen status, patency, compression response and clinical interpretation remain outside those scope limits. [Duct replay](recipes/ducts-protected-r01/README.md) · [Signed task evidence](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-axilla-wave-5a/reviews.json)

Wave 2 retained both issued duct exports. The shared 12,000-face trial kept all 44 closed envelopes and the protected cuts. Its survey outline moved by 1.25 px across the 24 frozen views, beyond the strict limit of less than 1 px. The 18,000-face trial also missed the survey limit at 1.35 px. [Wave 2 qualification](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/asset-reconciliation-wave-2.md#slice-2a--hra-breast)

## Replay

Use the repository’s Python 3.12 package and the pinned [recipe dependencies](requirements.txt) in an isolated environment. Hydrate the [HRA breast GLB](../breasts_hra/exports/teaching-economy-r01/README.md) and recover the HRA female skin GLB at the digest recorded in `reference.json`. From the repository root, set `PYTHONPATH` to include `experiments/ultrasound-sweep`, then supply fresh scratch destinations.

```sh
python models/breast_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/breast/replay-one --references
python models/breast_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/breast/replay-two --references
python models/breast_ultrasound/verify.py \
  .artifacts/us-wave3a/breast/replay-one .artifacts/us-wave3a/breast/replay-two \
  "$BASELINE_SWEEPS" .artifacts/us-wave3a/breast/geometry-check.json
```

`BASELINE_SWEEPS` is the retained study's original `sweeps` directory. The verifier rejects changed pose, scan, section, skin or papilla payloads at the protected frames. Add `--include-trials` to rerun both held duct candidates and reproduce their nonzero gate result.

The [focused papilla receipt](evidence/papilla.json) records the original geometry digest, two independent replays, and a maximum deformed probe-contact residual of 0.379 mm at 0 and +3 mm pressure across all 49 focused poses. Replay and verify the focused port separately.

```sh
python models/breast_ultrasound/rebuild_papilla.py "$HRA_SKIN" .artifacts/us-wave3a/duct-retry/replay-1 --references
python models/breast_ultrasound/rebuild_papilla.py "$HRA_SKIN" .artifacts/us-wave3a/duct-retry/replay-2
python models/breast_ultrasound/verify_papilla.py \
  .artifacts/us-wave3a/duct-retry/replay-1 .artifacts/us-wave3a/duct-retry/replay-2 \
  "$BASELINE_SWEEPS" .artifacts/us-wave3a/duct-retry/papilla-receipt.json
```

## Authored posterior tissue context

The chest-wall backing is fixed in the authored HRA breast case. Both native sweeps use the same body and preserve the original pectoral context. The survey section samples the backing at frames 12 and 48. Both focused shallow sections exclude it and use the sagittal 3D overview.

Replay the existing authored backing with the pinned HRA skin using `python models/breast_ultrasound/rebuild_posterior.py HRA_SKIN FRESH_DIR`. The four-axis review covers static posterior depth order.

The separate pectoralis port retains both authored tapered shells at their exact shared case coordinates. The survey sections sample the muscle layer at frames 12 and 48. The focused shallow sections exclude it, and the torso-hidden sagittal overview establishes its position anterior to the backing. The retained 21,160 triangles and 380,936 bytes preserve both lateral turning silhouettes. A single lower-density comparison kept the saved depth order and crossed the frozen outline tolerance on each isolated taper. Replay the retained bilateral pectoralis with `python models/breast_ultrasound/rebuild_pectoralis.py HRA_SKIN FRESH_DIR`.
