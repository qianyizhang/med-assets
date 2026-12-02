# Mid fetal orientation display ports

- Locate the modeled fetal bladder between the paired umbilical arteries at frame 36.

The display uses the original authored maternal frame at 1.5 mm per scene unit. The source mesh identities, sampling, output hashes, and named use are in [inputs.json](inputs.json). The recipe uses the existing topology-preserving quadric reducer without smoothing. The bladder first joins eight bit-identical sampling positions and discards the 16 repeated-index faces.

Run from the repository root in the pinned sweep Python environment. Add the repository root and experiments/ultrasound-sweep to PYTHONPATH and set OMP_NUM_THREADS=1. Run python models/pregnancy_mid_ultrasound/recipes/fetal-tail-r01/rebuild.py with a fresh output directory. This display scope is static orientation in the modeled geometry. Its acquisition and Worked chapters retain their original geometry and measurements.
