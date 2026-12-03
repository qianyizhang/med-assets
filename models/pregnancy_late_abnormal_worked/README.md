# Calibrated 32-week abnormal biometry

Use the fitted head contour, abdominal skin and ossified right femoral shaft in the saved late-growth visit. The closed head and abdominal sections reproduce the selected circumference geometry. The fitted internal landmarks use the same lateral and anteroposterior calibration in the original fetal space. The right femur ends stop at the saved ossified diaphyseal endpoints.

The package uses the original maternal RAS frame at 1.5 mm per scene unit. The [inputs](inputs.json) identify the native placenta-independent fetal fields, governed donor meshes and original worked placement. The [owner record](asset.record.json) holds the fitted ports. The visit binds the original native maternal wall, cavity, exterior, cord and HRA-derived r04 placenta separately.

Replay with the pinned Wave 5 Python 3.12 environment.

```sh
python models/pregnancy_late_abnormal_worked/rebuild.py "$FRESH_EXPORTS"
```

Compare exact bytes against the owner record. Use the [worked visit replay](../../lessons/ultrasound-anatomy/visits/pregnancy-late-abnormal/README.md) to qualify the saved cuts and each caliper endpoint.

## Wave 2 placement audit

Keep all eight `r01` ports. The five indexed donor fits require scales down to 0.8601 and leave 0.51–3.75 mm maximum proper rigid residuals. The local head and abdominal outlines and measured femoral shaft use separate topology from the stage surfaces.
