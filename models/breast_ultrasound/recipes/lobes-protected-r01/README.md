# Reviewed mammary-lobe display

## Shared native export

The survey and focused players use one native bilateral mesh. The survey applies
`breast-supine-r01`. The focused route keeps the native placement. The reduction
starts from the exact focused one-pass control and excludes eight contractions
that touch either route's protected cut neighborhoods. The result uses 149,864
triangles and 2,694,440 bytes.

Replay the [pinned shared inputs](shared-inputs.json) with the same Blender and
Python environment used for the original controls. Choose a fresh output
directory and verify the exported mesh against both acquisitions.

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
python models/breast_ultrasound/recipes/lobes-protected-r01/rebuild_shared.py \
  --blender "$BLENDER" --work "$LOBE_REPLAY"
python models/breast_ultrasound/recipes/lobes-protected-r01/verify_shared.py --work "$LOBE_REPLAY"
```

The four cut departures stay within 0.000004 mm at frames 12 and 48. The
unprotected focused control posed for the survey moves the frame 48 cut by
0.149 mm, exceeding the 0.100 mm limit. All 24 views per route preserve the
projected openings and stay within 0.25 px of both the stock and issued
outlines. The comparison preserves the indexed topology, including inherited
open seams. The Worked screening and limited visits use the lobes for display
orientation. [Matched views and measurements](../../../../experiments/ultrasound-sweep/development/asset-reviews/breast-lobes-shared-r01/reviews.json)

## Historical survey and focused exports

Rebuild each bilateral HRA lobe display from the exact native nodes and its original Gallery Discovery archive. The survey uses its published supine fit. The focused route uses its native fit. Both preserve the saved 3D orientations while using fewer bytes. The frozen final pass applies the two reviewed lists of 375 contractions per side. The matching projected masks preserve interior openings and outer silhouettes at all 24 tested views. No new contraction selection runs during replay.

Use the [pinned Blender build, Python packages, HRA donor and verified ZIPs](inputs.json). From the repository root, choose a fresh output directory and run:

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
python models/breast_ultrasound/recipes/lobes-protected-r01/rebuild.py \
  --blender "$BLENDER" --work "$LOBE_REPLAY"
python models/breast_ultrasound/recipes/lobes-protected-r01/verify.py --work "$LOBE_REPLAY"
```

The first command regenerates the exact stock and one-pass reference controls, applies the frozen lists, and writes the two historical ports. The second compares the full held masks and stock outlines across 24 views for each route, the four in-field cuts and indexed topology. The survey uses 149,790 triangles and 2,693,108 B. The focused route uses 149,848 triangles and 2,694,152 B. Both pass 150,000 triangles and 4 MB with 210 and 152 triangles of margin. The preserved scope covers the named static lobe orientation at frames 12 and 48. The saved scans and overlays belong to the unchanged modeled acquisition.
