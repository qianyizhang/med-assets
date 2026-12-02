# Reviewed mammary-lobe displays

Rebuild each bilateral HRA lobe display from the exact native nodes and its original Gallery Discovery archive. The survey uses its published supine fit. The focused route uses its native fit. Both preserve the saved 3D orientations while using fewer bytes. The frozen final pass applies the two reviewed lists of 375 contractions per side. The matching projected masks preserve interior openings and outer silhouettes at all 24 tested views. No new contraction selection runs during replay.

Use the [pinned Blender build, Python packages, HRA donor and verified ZIPs](inputs.json). From the repository root, choose a fresh output directory and run:

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib"
python models/breast_ultrasound/recipes/lobes-protected-r01/rebuild.py \
  --blender "$BLENDER" --work "$LOBE_REPLAY"
python models/breast_ultrasound/recipes/lobes-protected-r01/verify.py --work "$LOBE_REPLAY"
```

The first command regenerates the exact stock and one-pass reference controls, applies the frozen lists, and writes the two exact ports. The second compares the full held masks and stock outlines across 24 views for each route, the four in-field cuts and indexed topology. The survey uses 149,790 triangles and 2,693,108 B. The focused route uses 149,848 triangles and 2,694,152 B. Both pass 150,000 triangles and 4 MB with 210 and 152 triangles of margin. The preserved scope covers the named static lobe orientation at frames 12 and 48. The saved scans and overlays belong to the unchanged modeled acquisition.
