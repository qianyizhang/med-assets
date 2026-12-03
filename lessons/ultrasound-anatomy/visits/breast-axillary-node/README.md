# Worked bilateral axillary morphology

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The registered right long- and short-axis chapters cut the same modeled level I node. They show a focal thick anterior cortex and a smaller retained hilum displaced toward depth. The separately placed left comparison shows a thin cortex and a bright retained hilum. Each saved cut is frame 12. The modeled report keeps its original impression and the long-axis chapter keeps the separate standalone right atlas exemplar. The original schematic supplies illustrative color-flow context.

| Saved chapter | Original schematic | Registered cut |
| --- | --- | --- |
| Right level I long axis | 4.4 mm cortex, 28 mm length | 5.0 mm cortex, 28.0 mm length |
| Right level I short axis | 3.8 mm cortex, 9.2 mm short axis | 4.9 mm cortex, 8.4 mm short axis |
| Left level I long axis | 2.8 mm cortex | 2.7 mm cortex |

The registered cortex caliper runs from the anterior capsule to the anterior hilar surface. The independent right sections measure 5.00 and 4.93 mm at that wall, with 1.36 and 0.91 mm between the posterior hilar surface and capsule on the corresponding lines. The in-plane cortex calipers lie within 6.72° of the capsule normal. The model witness compares the displayed metrics with both endpoints of independent triangle intersections in native millimetres. [Numerical evidence](../../../../.artifacts/wave-5b-bundles/batch-3/axilla/final-gate/breast-accuracy.json)

## Held saved chapter

`axillary-tail-diagnostic` remains in the original case as the saved coverage exercise. The HRA breast sources support an upper-lateral superficial fat and pectoralis window. They supply neither an independently identified continuous glandular axillary tail nor the full posterior coverage needed to teach the saved medial-to-lateral diagnostic pass. The held chapter needs source-backed continuity and full relevant depth before a registered substitution. The three level I morphology cuts have their own placements and remain available for review.

## Independent review evidence

| Review axis | Evidence |
| --- | --- |
| Anatomy | Compare the grayscale frame, identical-plane color overlay, exterior model and exterior-hidden hilar model. Both right cuts show the focal wall thickening and posteriorly displaced retained hilum. The left comparison uses its own HRA skin contact and normal donor morphology. The packet’s images isolate the four variant meshes so contour and contrast can be judged. [Paired views](../../../../.artifacts/wave-5b-bundles/batch-3/axilla/axillary-morphology-review.png) |
| Geometry | Each of the four exported shells is one closed, outward manifold with zero nonincident self-intersections. Subdividing each hilar mesh and subtracting a conservative covering radius from its minimum sampled outer-surface distance bounds separation everywhere at 0.112 mm on the right and 0.130 mm on the left. Inspect the exact section, saved contact and measurement results independently of the neutral shape render. [Topology](../../../../.artifacts/wave-5b-bundles/batch-3/axilla/topology.json) · [Saved poses and independent sections](../../../../.artifacts/wave-5b-bundles/batch-3/axilla/final/axilla-reference.json) |
| Provenance | The four variants retain the standalone r02 donor tessellation. Right capsule deformation, right hilar displacement and the separate native right and left placements rebuild from the exact HRA female skin and the two governed donor ports. The asset declaration binds the recipe, exact bytes, upstream attribution and use case. This is an authored comparison in one HRA coordinate frame at 1.5 mm per unit. [Model and source lineage](../../../../models/axillary_nodes_worked/README.md) |
| Delivery | The capsule and hilum use 1,600 and 750 triangles per side. Each pair uses 42,364 uncompressed mesh bytes. All four direct AssetKit ports resolve to their declared bytes. The visit declares a missing right hilum control to test scoped right measurements and report availability while preserving the left comparison. [Port check](../../../../.artifacts/wave-5b-bundles/batch-3/axilla/assetkit-ports.log) · [Visit declaration](visit.json) |

## Replay

Use the [sweep environment](../../../../experiments/ultrasound-sweep/README.md#replay), Trimesh 5.2.0 and Node 24. Set `HRA_SKIN` to the exact female skin asset if it lives outside the repository’s breast staging directory. Rebuild the four exports with the [asset recipe](../../../../models/axillary_nodes_worked/README.md#replay). From the repository root, run the independent witness and native renderer comparison with a fresh output directory:

```sh
visit_dir=experiments/ultrasound-sweep/worked_slicer/visits/breast-axillary-node
batch_bundle=.artifacts/wave-5b-bundles/batch-3
PYTHONPATH=experiments/ultrasound-sweep:sites/anatomy-gallery/tools \
  python "$visit_dir/reference.py" --visit "$visit_dir/visit.json" \
  --freeze "$batch_bundle/common/frozen-hra.json" \
  --reference "$batch_bundle/axilla/final/axilla-reference.json" \
  --output "$FRESH_OUTPUT"
```
