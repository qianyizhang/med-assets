# Late fetal orientation display ports

- Locate the thin modeled midline falx in the oblique head view and head section at frame 12.
- Distinguish the paired modeled femoral shafts in the sagittal scene and locate the long diaphysis in the full frame-48 section.

The display uses the original authored maternal frame at 1.5 mm per scene unit. The source mesh identities, sampling, output hashes, and named use are in [inputs.json](inputs.json). The recipe uses the existing topology-preserving quadric reducer without smoothing.

Run from the repository root in the pinned sweep Python environment. Add the repository root and experiments/ultrasound-sweep to PYTHONPATH and set OMP_NUM_THREADS=1. Run python models/pregnancy_late_ultrasound/recipes/fetal-tail-r01/rebuild.py with a fresh output directory. This display scope is static orientation in the modeled geometry. Its acquisition and Worked chapters retain their original geometry and measurements.
