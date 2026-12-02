# Modeled 20-week cervical canal

Replay the exact cervical-canal mesh in the authored maternal RAS frame at 1.5 mm
per scene unit. Its retained recovery member and field dependencies are in
[inputs.json](inputs.json). The placenta sweep uses it for static orientation at
frame 12. The full saved section at frame 48 misses the canal.

Use the pinned study environment described in the [owner README](../../README.md).
Run the following command from repository root with a fresh output directory.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/shared-context-r03/rebuild.py "$FRESH_OUTPUT"
```

The output must reproduce the archived SHA-256, byte count and triangle count.
