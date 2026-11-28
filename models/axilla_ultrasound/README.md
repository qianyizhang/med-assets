# Right axillary node and hilum

Use the standalone right axilla at frame 12 to find the long axis of the modeled node and distinguish its outer cortex from the enclosed fatty hilum. Frame 48 provides a second, cross-axis view. The model supports 3D exterior orientation and relative landmark placement. The worked axillary-node examination supplies its own exercise and acquisition evidence.

The [authored recipe](../../experiments/ultrasound-sweep/axilla_anatomy.py) places both oval shells in the right anterior axillary fold, 16 mm from the model's original skin-contact point. The HRA female skin v1.3 by Kristen Browne and Heidi Schlehlein supplies the placement and torso context under CC BY 4.0. Axillary node, hilum and surrounding vessel and muscle geometry are modeled. Pathology assessment, diagnostic criteria and clinical dimensions require separate evidence. The [pinned reference](reference.json) identifies the atlas input, authored scripts, source meshes, scene axes and saved acquisitions.

## Geometry evidence

The candidate takes a subset of the existing analytic shell samples. It preserves both longitudinal endpoints and keeps the authored hilar indentation in the cortex. The node and hilum remain distinct outward closed shells, with no detected degenerate faces or self-intersections. The enclosed hilum stays disjoint from the exterior shell.

| Port | Triangles | Packed bytes | Maximum sampled 3D deviation | Turning silhouette at 3 px/mm |
|---|---:|---:|---:|---:|
| `axillary-node` | 1,600 | 28,832 | 0.082 mm | 0.50 px |
| `fatty-hilum` | 1,600 | 28,832 | 0.046 mm | 0.35 px |

The dense authored meshes each had 3,968 triangles and used 71,456 bytes. The [geometry receipt](evidence/geometry.json) records the exact two clean replays, 24-view silhouettes, topology and the long- and short-axis cuts. Their largest sampled in-plane separation was 0.041 mm. The study builder keeps the original scan, overlay and pose pipeline.

## Replay

Use the [study Python environment](../../experiments/ultrasound-sweep/README.md#replay). Set `PYTHONPATH` to include `experiments/ultrasound-sweep` and use the HRA female skin GLB at the digest in `reference.json`. Build into fresh directories. `BASELINE_AXILLA` points to the original `sweeps/axilla` directory.

```sh
python models/axilla_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/axilla/replay-one --references
python models/axilla_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/axilla/replay-two --references
python models/axilla_ultrasound/verify.py \
  .artifacts/us-wave3a/axilla/replay-one .artifacts/us-wave3a/axilla/replay-two \
  "$BASELINE_AXILLA" .artifacts/us-wave3a/axilla/geometry-check.json
```
