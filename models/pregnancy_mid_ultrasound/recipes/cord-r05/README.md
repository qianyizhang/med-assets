# Modeled 20-week cord display

Replay the reviewed static cord exterior at 1.2 mm sampling in the unchanged
authored maternal RAS frame. The [source ledger](inputs.json) identifies the
geometry, source field, original recovery archive and the two named frame-48
standalone uses. The original 0.9 mm cord remains the acquisition and Worked
source.

Use the pinned study Python environment in the [owner README](../../README.md).
Run from the repository root with a fresh destination:

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/cord-r05/rebuild.py "$FRESH_OUTPUT"
```

The result must reproduce the exact archived review identity. The body supports
static orientation of the fetal insertion and posterior placental approach.
The local change next to the disc reaches 1.179 mm. Fine attachment shape and
clinical measurements require separate evidence.
