# Mid-trimester feet orientation

At Mid Spine and Limbs frame 48, locate the modeled foot ossification landmarks in the oblique and sagittal views beside the matched magnified section. The display keeps the native authored maternal coordinates at 1.5 mm per scene unit.

The recipe replays the pinned exact stock and the 13,000-face guarded Q10 preimage, then applies the three constrained Q12 displacements. See [inputs.json](inputs.json) for the exact recipe and mesh identities. The output retains all 14 shells, Euler 22 and all 8,629 protected source facets.

Use the pinned sweep Python environment with OMP_NUM_THREADS=1. Add experiments/ultrasound-sweep to PYTHONPATH. From the repository root, run python models/pregnancy_mid_ultrasound/recipes/feet-q12-r01/rebuild.py with a fresh output directory. The named use covers static orientation in the authored field. The original acquisition and Worked source geometry retain their exact identities.
