# Modeled 20-week maternal context

Replay the three static context surfaces with the [owner's study Python environment](../../README.md) and a fresh output path.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/containers-r06/rebuild.py "$FRESH_OUTPUT"
```

The [input ledger](inputs.json) pins the exact original field extraction, owner reduction code, recovery members, native maternal RAS frame, and output identity. The original packed surfaces are the reduction source. The same topology-preserving quadric error recipe uses no fairing or refit. The uterine material has an outer boundary and a separate inward-facing boundary. The cavity and maternal bladder each have one closed outward shell.

The womb wall and cavity provide context for the saved mid-brain, mid-heart, mid-abdomen, mid-spine and mid-placenta scene stops. The mid-placenta frame-12 scene and section also locate the modeled maternal bladder anterior to the lower wall. Frame 48 misses the bladder in section. The saved anatomy overlays omit the cavity role. The standalone exports support static orientation. Measurements of wall thickness, amniotic fluid, attachment, or clinical findings require other evidence.
