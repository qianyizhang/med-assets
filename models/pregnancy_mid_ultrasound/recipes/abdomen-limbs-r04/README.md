# Modeled 20-week abdomen and hand ports

Replay the modeled stomach, kidneys, renal pelves, umbilical arteries, umbilical vein, and hand ossification landmarks from their authored fields. The exports retain the maternal origin, right-handed RAS axes, and 1.5 mm scene units of the standalone sweeps. [Source and recovery identities](inputs.json)

Use the pinned study environment described in the [owner README](../../README.md). Run this command from repository root with a fresh output directory.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/abdomen-limbs-r04/rebuild.py "$FRESH_OUTPUT"
```

All six outputs must match their archived SHA-256, byte size, and triangle count. Use the abdomen sweep at frames 10, 24, 36 and 48 for the in-plane relationships listed in the owner README, and the spine and limbs sweep at frame 36 for the hand ossification landmarks. The named tasks cover static orientation to the authored anatomy. Acquisition, biometry, hand function, vessel patency, flow and diagnostic claims require their own evidence.
