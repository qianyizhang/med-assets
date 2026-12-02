# Modeled 20-week heart and thorax

Replay the display meshes for the standalone mid-heart study in the original maternal RAS frame at 1.5 mm per scene unit. The exact authored fields, sampling, stock and display identities are pinned in [inputs.json](inputs.json). Preserve the modeled chamber and outflow envelopes, paired lungs, diaphragm, caval course and tracheal placement for static orientation. The modeled acquisition continues to use the original dense fields for these parts. Scope covers static orientation in a single authored subject. Clinical grading, measurements, flow and structural continuity need separate evidence.

| Display part | Proposed orientation task |
| --- | --- |
| `aortic_outflow` | Locate the modeled aortic outflow beside the left ventricular body at the saved frame-22 stop, then distinguish its profile from the other upper thoracic vessels at frames 42 and 48. |
| `diaphragm` | Locate the bowed inferior boundary below the modeled heart and lungs in the frame-8 oblique scene, using the corresponding overlay for orientation. |
| `left_atrium` | Locate the small modeled posterior-left atrial surface relative to the left ventricle at the saved frame-8 four-chamber stop. |
| `left_ventricle` | Locate the modeled left ventricular body in the frame-8 chamber arrangement and orient it to the illustrated aortic outflow at frame 22. |
| `lungs` | Locate the paired modeled pulmonary envelopes on either side of the heart at the saved frame-8 stop. |
| `pulmonary_outflow` | Locate the modeled pulmonary outflow beside the right ventricular body at frame 35, then distinguish its upper thoracic profile from the aortic and caval profiles. |
| `right_atrium` | Locate the modeled posterior-right atrial surface relative to the right ventricle at the frame-8 four-chamber stop. |
| `right_ventricle` | Locate the modeled right ventricular body in the frame-8 chamber arrangement and orient it to the illustrated pulmonary outflow at frame 35. |
| `superior_vena_cava` | Locate the modeled caval profile on the right of the two outflow profiles at the saved frame-42 and frame-48 upper-chest stops. |
| `trachea` | Locate the modeled tracheal profile behind the upper thoracic vessel profiles in the saved frame-48 section and corresponding 3D views. |

Run from repository root in the pinned mid-trimester study environment. Output must be a fresh directory.

```sh
PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep" OMP_NUM_THREADS=1 python models/pregnancy_mid_ultrasound/recipes/cardiac-landmarks-r01/rebuild.py "$OUTPUT"
```
