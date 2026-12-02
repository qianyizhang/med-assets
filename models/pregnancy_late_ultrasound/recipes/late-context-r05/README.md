# Modeled late-trimester context ports

Replay the cavum septi pellucidi, thalami, fetal stomach, modeled umbilical vein, spine, cervical canal and maternal bladder. The exports use the authored maternal origin, right-handed RAS axes and 1.5 mm scene units of the standalone sweeps. The source and recovery ledger records exact bytes and each named reader. [Replay inputs](inputs.json)

Use the pinned study environment linked by the owner README. Run from repository root with a fresh output path.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_late_ultrasound/recipes/late-context-r05/rebuild.py "$FRESH_OUTPUT"
```

All seven outputs must match their archived SHA-256, byte size and triangle count. The same venous body serves the saved abdominal plane and the fetal cord insertion, with a separate review for each task. The saved views show static orientation in one authored case. Clinical biometry, vessel flow, patient positioning and diagnostic judgments require separate evidence.
