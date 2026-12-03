# Breast fat envelopes

The [shared native export](shared-inputs.json) supports identification of the fat envelope at frames 12 and 48 of the breast-layer survey and focused subareolar sweep. The survey applies `breast-supine-r01` at load time. The focused route uses the stored placement. The source meshes are the exact HRA right and left fat nodes. The scientific dependency versions, original Discovery ZIPs and Blender build are pinned in [inputs.json](inputs.json).

The shared recipe replays the original survey edge contractions from the pinned dense supine fit. It preserves the original survey section and turning-outline guards and adds source triangles that can intersect the saved focused field. It uses native source coordinates for the finished mesh. It also checks exact recovery of the issued survey reduction as a control. Both standalone cuts move at most 0.000028 mm. The 24-view outline departure is at most 0.75 px. The resulting [closed Worked shells](../../../breast_worked_fat/README.md) preserve the tested stations within 0.467 mm, and the retroareolar cyst containment measurement is unchanged.

From the repository root, use Python 3.12, the pinned scientific dependencies and a fresh destination.

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
python models/breast_ultrasound/recipes/fat-envelope/rebuild_shared.py \
  --blender "$BLENDER" --work "$FAT_EXPORT_REPLAY"
```

The output includes `breast-fat.mesh` and the contraction receipt. The ordinary breast builder separately regenerates the modeled acquisition using the pinned female skin. The recipe measurements concern the named saved orientations and sections.

## Historical export recovery

To reproduce the exact superseded `r03` and `r04` meshes, run the original reducer into a separate fresh destination.

```bash
python models/breast_ultrasound/recipes/fat-envelope/rebuild.py \
  --blender "$BLENDER" --work "$HISTORICAL_FAT_REPLAY"
```

The output includes `r03/breast-fat.mesh`, `r04/breast-fat.mesh` and the contraction receipt.
