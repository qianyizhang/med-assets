# Areola display exports

The maintained export is the focused areola. The breast survey loads it with the supine pose. The recipe reproduces the original survey and focused comparisons.

Rebuild the bilateral areolar rings and tubercles from the four native HRA nodes, the saved contact fields and the original stock meshes in the verified Gallery Discovery ZIPs. The survey uses its published supine placement. The focused export uses its native placement, and its refinement samples the saved ordinary and +3 mm model states. Each refinement inserts only midpoints on source triangles. Both copies of a coincident edge receive the same split while the original normal seams stay separate.

Use Python 3.12 with the dependency versions in [inputs.json](inputs.json). Hydrate the native mammary GLB and the two verified Gallery Discovery ZIPs first. From the repository root, choose a fresh output path and run:

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
python models/breast_ultrasound/recipes/areola-adaptive/rebuild.py --work "$AREOLA_REPLAY"
```

The recipe verifies each archive and reproduces its exact stock body before writing the two accepted mesh exports and `rebuild.json`. The [historical scene](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/scene.js) displayed those contact fields. Geometry replay uses the pinned stock meshes and pose archives. The [runtime package](../../../../packages/ultrasound-runtime/) owns current playback. The protected display fits support locating the ring at survey frame 12 and the exposed crescent at focused frame 48. The focused comparison at frame 12 demonstrates modeled surface seating. Most of the focused ring is hidden by the probe. Full-ring traces, physical compliance and measurements require other evidence.
