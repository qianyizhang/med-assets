# Right breast ultrasound teaching surfaces

Use the right breast layer survey at frame 12 to locate the modeled fibroglandular mantle between the superficial fat and the deeper chest-wall layers. Use the focused subareolar route at frame 48 to locate the surface papilla relative to the modeled region behind it. The atlas-derived sweeps and the worked chapters are separate acquisitions. Clinical density assessment, lesion detection, duct patency and contour measurements require other evidence.

The package derives its source anatomy from [the existing HRA breast owner](../breasts_hra/asset.record.json). The exact HRA breast GLB and separate v1.3 female skin supply the native fat, lobule and nipple landmarks. The survey applies its existing supine profile. The focused route keeps the separate atlas-native placement and modeled papillary base. The atlas-to-sweep transform preserves right, anterior and superior axes at 1.5 mm per stored unit. See the [fixed acquisition and inputs](reference.json) and [HRA credits](../breasts_hra/exports/source-candidate-02/ATTRIBUTION.md). The female skin is credited to Kristen Browne and Heidi Schlehlein under CC BY 4.0.

## Geometry evidence

| Port | Result |
|---|---|
| `fibroglandular-zone` | The recipe fairs the paired mantle outline and rounds the wall transition. The interior heightfield and the gross anterior/posterior placement remain recognizable. The closed outward shell uses 5,200 triangles and 93,632 bytes. The worst sampled 3D distance to the fixed authored mantle is 1.26 mm in either direction. The maximum departure from the dense faired contour is 0.56 px across 24 turning views at 3 px/mm. The saved frame 12 contour differs by up to 0.79 mm in the native image plane. |
| `nipple` | The focused display retains the HRA-derived right papilla and its modeled base. On the left, a short seam closes the two existing atlas rims for display. The two closed outward shells use 8,000 triangles and 144,056 bytes. The 24-view contour differs from the dense closed reference by 0.35 px. The maximum sampled 3D discrepancy from the previous export is 0.76 mm, at the left display closure. At focused frame 48, the native image-plane contour differs by up to 0.013 mm. |
| Ducts | Two route-specific trials replaced intersecting terminal surfaces with a local 0.10 mm exterior union. The original large branches and the nipple landmarks constrain this display. Each trial has 44 outward closed shells, 8,000 triangles, zero detected self-intersecting faces and a worst sampled 3D discrepancy of 0.40 mm. The full turning boundary differs from the dense reference by 6.15 px on both trials. Small gaps appear or disappear where projected ducts overlap. Both trials are held and the two routes retain their current duct meshes. The surface union provides no evidence of lumen continuity. |

The [geometry receipt](evidence/measurements.json) records the two exact clean replays, the candidate topology checks, the bidirectional sampled distances and the full boundary failures. The matching acquisition scans and overlays come from the existing breast builder. The cleaner display uses the same pose and tissue-sampling logic.

The follow-up duct trials preserve closure and branch placement at the 8,000-triangle cap. Their best frozen outline departures are 4.51 px for the survey and 2.25 px for the focused view against the 1.0 px limit. Independent point sampling also finds projected gaps between branches that lie several millimetres apart in depth. Both display ports remain held. [Wave 3A trial results](../../records/campaigns/ultrasound-refinement/wave-3a/delivery.json)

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
