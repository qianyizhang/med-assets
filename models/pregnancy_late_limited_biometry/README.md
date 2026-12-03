# Modeled limited 32-week biometry

These [nine replayable ports](asset.record.json) support the [late limited visit](../../lessons/ultrasound-anatomy/visits/pregnancy-late-limited/README.md). The calibrated head wall preserves the 286 mm circumference and the ossified femoral shaft preserves the 61 mm centerline span. The head and abdominal landmarks derive from the separate governed [late fetal donor ports](../pregnancy_late_ultrasound/README.md). A softly echogenic intracranial volume follows the exact inner calvarial wall and gives the anechoic cavum a grayscale boundary. The abdominal skin registers the incomplete visible circumference in two differently shadowed acquisitions.

All outputs use the exact frozen maternal RAS placement and 1.5 mm per scene unit. The fetal-local coordinate fit applies to the named organs once. The maternal cavity, wall, cord, and independent HRA-derived placenta keep their original registered frames. The model supplies synthetic anatomy for the named teaching views.

Run from the repository root with the pinned 32-week sweep Python environment.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
uv run python models/pregnancy_late_limited_biometry/rebuild.py "$FRESH_EXPORT_DIRECTORY"
```

The replay checks the source pins, generated geometry and exact export bytes.

## Wave 2 placement audit

Keep all nine `r01` ports. The five indexed donor fits require scales of 0.9524–1.0531 and leave 0.35–1.93 mm maximum proper rigid residuals. The two contour walls, intracranial volume and femoral shaft use separately built geometry that preserves this visit’s measurements and limitations.
