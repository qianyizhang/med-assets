# Limited 32-week growth assessment

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The 11 acquisition chapters keep their frozen frame-8 or frame-42 stops. The visit retains independently available HC and FL, and the prior 1,205 g point from 28 weeks. The present AC, deepest vertical pocket, estimated fetal weight, and Doppler classification remain unavailable.

| Acquisition | Evidence |
| --- | --- |
| Presentation and placental position | Native maternal alignment and the exact anterior HRA-derived r04 placenta. A baseline comparison preserves all 11 rows from the audited 28 uses. |
| Head and femur | HC 286.0 mm and FL 61.0 mm from the registered contour and shaft ends. Both endpoints for each saved measurement pass the 0.5 mm gate. Three acquired grayscale traverses separate the cavum from the adjacent intracranial tissue on both sides. |
| Abdominal circumference | Two differently oriented views obscure part of the required circumference. Disabling each mask restores target echoes. |
| Fluid | Both lateral windows hide or clip at least one necessary tissue interface on the sampled maternal-vertical lines. The repeat uses a laterally translated crop. |
| Interval chart | Retains prior 1,205 g. Acquired inputs include HC and FL, with the incomplete AC leaving the current estimate unplotted. |
| Umbilical artery | Two separate, steered, visible free-loop gates at nodes 6 and 8. Their interrupted envelopes withhold PSV, EDV and resistance classification. |

The frozen 79.56 mm head crop clips the 101.34 mm AP span of the calibrated circumference. The registered head crop uses 112 mm depth around the same target and transform. The `biometry-femur` view carries the r03 fetal exterior in 3D. Its B-mode sections use the fitted shaft, cavity, and placenta. The native fetal exterior misses a narrow contour at saved frame 8, with a 1.00 mm p95 difference from the continuous exterior.

The ordinary `playable-chapters.js` repeat samples node 12 inside the fitted placenta and uses a whole-cord trace. The overlay uses the [governed arterial lumen](../../../../models/pregnancy_late_free_loop_artery/README.md) and a separately steered node-8 repeat. Both full gates lie outside the fetal and placental exclusions. The saved beam angles are 54.6° and 55.5°. Off-artery, off-plane, angle, alias and shadow controls suppress the signal.

The full-term HRA donor supplies placental morphology. The registered fit places it on the authored 32-week anterior uterine wall. The same exact [r04 shell](../../../../models/pregnancy_late_ultrasound/README.md#atlas-derived-placental-replay) serves 3D, B-mode and tissue overlays. The independent cut reference is the dense fitted HRA shell. The two steered arterial views use the new beam directions with this same anatomy.

## Replay

Use Node 24 and the study Python environment with the common late frozen source and pose files, the exact HRA placental donor, and the shared arterial package and steering evidence.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
export OMP_NUM_THREADS=1
uv run python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-late-limited/build.py \
  "$WAVE_5D_BATCH_BUNDLE"
```

The recipe rebuilds [visit.json](visit.json) and writes the exact authored accuracy and shadow evidence under `limited/`. Scoped exception proposals cover the four acoustic windows and two modeled interrupted arterial traces. The stage gate owns integrated Chromium qualification and timing.
