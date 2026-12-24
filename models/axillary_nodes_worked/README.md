# Worked axillary node capsule and hilum

The separately seated left window shows a thin cortex around a preserved bright fatty hilum. The right long and short cuts show the same modeled capsule with focal anterior cortical thickening and a smaller retained hilum displaced toward depth. The meshes express a fictional comparison. The separate standalone r02 view remains the reference for its normal atlas-adapted orientation task.

Both sides derive from the exact [r02 axillary capsule and modeled hilum](../axilla_ultrasound/README.md#atlas-adapted-r02). The fit preserves the donor tessellation. The right long direction changes scale to match the worked longitudinal chord. A monotone local anterior deformation thickens the right anterior cortex. The posterior hilar displacement and size change are explicit in the recipe. The left comparison places the donor morphology at the left anterior fold, which is found separately on the exact v1.3 HRA female skin. Both use native right, anterior and superior axes at 1.5 mm per stored unit.

The [AssetKit record](asset.record.json) binds the four export hashes, governed r02 donors and HRA female skin source by Kristen Browne and Heidi Schlehlein under CC BY 4.0. The donor adaptations and fatty-hilum limitations remain visible in the [upstream atlas record](../axilla_ultrasound/atlas_reference.json).

## Replay

Use the [sweep replay environment](../../experiments/ultrasound-sweep/README.md#replay) and the pinned skin source. The `--skin` argument accepts a relocated copy of the exact bytes. From this checkout:

```sh
PYTHONPATH=experiments/ultrasound-sweep python models/axillary_nodes_worked/rebuild.py \
  --skin "$HRA_SKIN" --output "$FRESH_OUTPUT"
```

The exported capsule contains 1,600 triangles and the hilum contains 750 triangles on each side. The [registered visit checker](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/breast-axillary-node/reference.py) cleanly reconstructs native placement, replays probe contact and subdivides the hilar faces to bound clearance throughout both inner surfaces. It separately intersects the delivered triangles and checks each authored caliper endpoint against the runtime cut. Color-flow, biopsy guidance and patient-specific claims remain outside the mesh evidence.
