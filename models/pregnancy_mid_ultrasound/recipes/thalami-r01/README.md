# Locate the paired thalami in the modeled 20-week head

At frame 20 of standalone Mid Brain, locate both modeled thalami beside the cavum in the magnified section and oblique 3D view. Axial 3D superimposes the lobes. The display uses the same authored maternal RAS frame and 1.5 mm scene units as the acquisition. This task covers static orientation.

The 2,000-triangle export preserves 695 oriented stock faces across the two medial contours. [Inputs](inputs.json) identifies the authored source, guard selection, exact output and extraction scale. [Protected stock face indices](protected-faces.txt) are zero-based in the packed stock face order.

Use the documented study runtime and PyMeshLab 2025.7.post1. Run from repository root with a fresh output directory.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/thalami-r01/rebuild.py "$PWD" "$FRESH_OUTPUT"
```
