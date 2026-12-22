# Liver · full-scene teaching edition

Find the posterior bare area relative to the anterior surface of the HRA liver.

This edition packed the vertex normals using three signed normalized bytes in a four-byte stride with the standard glTF `KHR_mesh_quantization` extension. Worst measured normal direction change is 0.372°. Positions, topology, materials, all names and scene placements are exact. The full 8-mesh scene uses 41,470 triangles and 595,352 bytes, saving 168,128 bytes (22.0%).

[Teaching views](../../../../reviews/teaching-assessments/reopen-economy/views/liver-updated.webp) · [Original views](../../../../reviews/teaching-assessments/reopen-economy/views/liver-original.webp) · [Historical measurements and comparison](../../../../reviews/teaching-assessments/reopen-economy/README.md) · [Source and terms](../../ATTRIBUTION.md)

The [original export](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/liver/exports/hra-female-v1.10-r02/liver.glb) is the canonical input. Both files use the same model scope. The [review](../../../../reviews/teaching-assessments/reopen-economy/campaign-assessments.json) describes the protected landmarks and anatomical limits. Local size and image comparisons qualify the stated task. Distribution and frame-rate measurements require separate evidence.

## Rebuild

From the repository root, use the [restored source](../../../../transport/README.md#on-demand-gallery-revisions) and Python 3.12. The recipe checks the new output against the reviewed SHA-256 and byte count before writing it to a fresh directory.

```sh
uv run python tools/rebuild_asset.py models/liver/recipes/teaching-economy-r02.json .artifacts/rebuild-liver-teaching-economy-r02
```
