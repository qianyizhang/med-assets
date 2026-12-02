# Breast fat envelopes

These exports support identifying the fat envelope relative to the right breast layers at frames 12 and 48 of each standalone sweep. Both placements derive from the exact HRA right and left fat nodes. The survey applies its published supine profile. The focused route keeps the separate native placement. Both retain the saved imaging fields and original turning outlines.

Use Python 3.12 with the scientific dependency versions in [inputs.json](inputs.json), the exact HRA GLB and Blender, and the two verified original Discovery ZIPs. From the repository root:

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib"
python models/breast_ultrasound/recipes/fat-envelope/rebuild.py \
  --blender "$BLENDER" --work "$FAT_EXPORT_REPLAY"
```

The recipe regenerates the original fit, its protected saved-field and turning-outline faces, and each exact reduced export. The fresh output includes `r03/breast-fat.mesh`, `r04/breast-fat.mesh`, and a contraction receipt. The ordinary breast builder separately regenerates the existing modeled acquisition using the pinned female skin and places the independently governed display.

The reduced mesh applies to each named static orientation task. The existing four tissue-sheet exceptions and the archived worked acquisition files retain their separate scope.
