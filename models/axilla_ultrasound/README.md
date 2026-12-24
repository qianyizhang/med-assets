# Right axillary node and hilum

Use the standalone right axilla at frame 12 to find the long axis of the modeled node and distinguish its outer cortex from the enclosed fatty hilum. Frame 48 provides a second, cross-axis view. The model supports 3D exterior orientation and relative landmark placement. The worked axillary-node examination supplies its own exercise and acquisition evidence.

The [authored study placement](../../experiments/ultrasound-sweep/axilla_anatomy.py) locates the node in the right anterior axillary fold, 16 mm from the unseated contact point. The HRA female skin v1.3 by Kristen Browne and Heidi Schlehlein supplies torso context under CC BY 4.0. Pathology assessment, diagnostic criteria and clinical measurements require separate evidence.

## Atlas-adapted r02

The cortex exterior uses the irregular capsule from the [generic HRA male lymph-node v1.2 atlas](../lymph_node/README.md). The donor's principal long axis follows the saved longitudinal probe direction. Its source-named efferent side points toward the beam. Teaching placement scales the donor to local spans of 18.8, 8.8 and 9 mm. The anchor, axis vectors and exact donor digest are in the [atlas reference](atlas_reference.json).

The original capsule has three small openings. Local caps and a 0.16 mm signed-distance reconstruction produce a closed acoustic envelope while preserving the donor's asymmetric poles and hilar indentation. The bright hilar volume uses a contracted outline from that envelope, placed toward the donor's modeled hilar side. The donor paracortex and medulla remain separate reference tissues. The fatty hilar geometry represents a modeled echo envelope.

The [r02 receipt](evidence/r02-geometry.json) records two exact replays of both closed outward shells with no detected self-intersections or degeneracy. The 1,600-triangle cortex exterior stays within 0.32 mm of the placed capsule in the sampled comparison. The 750-triangle hilar volume stays within 0.13 mm of its dense modeled envelope and sits inside the cortex without contact. The 2,350-triangle set uses 42,364 bytes.

The study builder regenerated 49 B-mode frames and 49 overlays from those exact ports. The probe poses and four regional context meshes reproduced byte-for-byte. Frame 12 shows the elongated dark cortex around the bright hilar volume. Frame 48 keeps the modeled node and deeper vessels distinct in short axis. Credits for the independent atlas geometry are retained in the [HRA source attribution](../lymph_node/ATTRIBUTION.md).

### Atlas replay

Use the [study Python environment](../../experiments/ultrasound-sweep/README.md#replay) with PyMeshLab 2025.7.post1 and point-cloud-utils 0.34.0, and hydrate the HRA lymph-node GLB. Set `PYTHONPATH` to include `experiments/ultrasound-sweep`. Use the pinned HRA female skin and fresh directories. Supply the previous and rebuilt `sweeps/axilla` directories to the verifier.

```sh
python models/axilla_ultrasound/rebuild_atlas.py "$HRA_SKIN" .artifacts/us-wave3a/anatomy-upgrades/axilla/replay-one --references
python models/axilla_ultrasound/rebuild_atlas.py "$HRA_SKIN" .artifacts/us-wave3a/anatomy-upgrades/axilla/replay-two --references
python models/axilla_ultrasound/verify_atlas.py \
  .artifacts/us-wave3a/anatomy-upgrades/axilla/replay-one \
  .artifacts/us-wave3a/anatomy-upgrades/axilla/replay-two \
  "$BASELINE_AXILLA" "$ATLAS_AXILLA" .artifacts/us-wave3a/anatomy-upgrades/axilla/atlas-check.json
```

## Historical schematic r01

The candidate takes a subset of the existing analytic shell samples. It preserves both longitudinal endpoints and keeps the authored hilar indentation in the cortex. The node and hilum remain distinct outward closed shells, with no detected degenerate faces or self-intersections. The enclosed hilum stays disjoint from the exterior shell.

| Port | Triangles | Packed bytes | Maximum sampled 3D deviation | Turning silhouette at 3 px/mm |
|---|---:|---:|---:|---:|
| `axillary-node` | 1,600 | 28,832 | 0.082 mm | 0.50 px |
| `fatty-hilum` | 1,600 | 28,832 | 0.046 mm | 0.35 px |

The dense authored meshes each had 3,968 triangles and used 71,456 bytes. The [geometry receipt](evidence/geometry.json) records the exact two clean replays, 24-view silhouettes, topology and the long- and short-axis cuts. Their largest sampled in-plane separation was 0.041 mm. The [r01 reference](reference.json) pins its earlier scan, overlay and pose inputs. The schematic meshes are replay outputs for the historical comparison. Current teaching uses the atlas-adapted r02 exports.

### Schematic replay

Use the [study Python environment](../../experiments/ultrasound-sweep/README.md#replay). Set `PYTHONPATH` to include `experiments/ultrasound-sweep` and use the HRA female skin GLB at the digest in `reference.json`. Build into fresh directories. `BASELINE_AXILLA` points to the original `sweeps/axilla` directory.

```sh
python models/axilla_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/axilla/replay-one --references
python models/axilla_ultrasound/rebuild.py "$HRA_SKIN" .artifacts/us-wave3a/axilla/replay-two --references
python models/axilla_ultrasound/verify.py \
  .artifacts/us-wave3a/axilla/replay-one .artifacts/us-wave3a/axilla/replay-two \
  "$BASELINE_AXILLA" .artifacts/us-wave3a/axilla/geometry-check.json
```

## Authored vessel context

The standalone right axilla uses two distinct authored vessel segments from the existing modeled field. The HRA female skin sets the placement and 1.5 mm scene frame. The separate HRA lymph-node source supplies the adapted node cortex. The artery and vein each use 2,560 triangles and 46,112 bytes. Their finite ends close the local teaching surfaces.

At frame 12, the vessels are visible behind the shallow 3D field, and the long-axis overlay shows the node alone. At frame 48, identify the blue vein below the node and the red artery deeper than the vein and in front of the deep muscular plane. Use the axial or coronal 3D view to see the relationship. The short-axis overlay shows the two authored sections. The assessment covers static orientation in this modeled scene. Flow, Doppler, disease assessment and clinical measurements require separate evidence. [Exact task reviews](../../experiments/ultrasound-sweep/development/asset-reviews/axilla-vessels-wave-5a/reviews.json)

Replay the two display exports with the pinned HRA female skin and the study's Python environment. Set `PYTHONPATH` to include `experiments/ultrasound-sweep` and choose a fresh output directory.

```sh
python models/axilla_ultrasound/rebuild_vessels.py "$HRA_SKIN" FRESH_DIRECTORY
```

The new AssetKit pins reuse the previously served mesh bytes. The anatomy builder keeps the existing vessel sampling, probe poses and raster output.

## Authored posterior tissue context

The existing deep muscular plane is an authored oval in the right axillary fold. The v1.3 HRA skin defines its placement. The default shallow frame 12 omits it from the section. Frame 48 reaches the plane under the node and vessels. The original pose, node and vessel sources keep their roles.

Replay with the pinned HRA skin and study Python using `python models/axilla_ultrasound/rebuild_muscle.py HRA_SKIN FRESH_DIR`. These exports support static orientation in the authored model.

## Shared torso and arm pose

The axilla selects the [shared native HRA torso](../breast_ultrasound/recipes/torso-shared-r01/rebuild.py) and its reviewed arm-abduction pose. The mesh and its vertex-indexed weights belong to the breast ultrasound package. The 49 saved probe apertures remain within the 0.20 mm limit. See [RGC-007](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) for the review and the native-frame pivot.
