# Authored first-trimester cord

This export preserves the exact cord already used by the first-trimester fetal profile and posterior placenta sweeps. Its one closed exterior follows the authored cord curve across the cavity. The fetal profile at frame 12 locates the loop outside the abdominal profile. The placenta sweep at frame 48 shows the cord section beside the posterior placental disc. Each route retains the same maternal RAS origin and 1.5 mm scene units.

Use the existing sweep Python environment and run from the repository root with `experiments/ultrasound-sweep` on `PYTHONPATH`.

```sh
python models/pregnancy_first_ultrasound/recipes/shared-context-r02/rebuild.py "$FRESH_EXPORT"
```

The [inputs](inputs.json) pin the source field, original 0.53 mm sampling, shared coordinates, packer, and exact output. The ordinary builder uses the same field for its original scan and overlay. The static exterior gives orientation only. Doppler flow, patency, clinical measurements and diagnosis require separate evidence.
