# Right ICA plaque · Wave 5C opt-in visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

All 25 saved chapters use the reviewed bilateral duplex atlas frame at frame 14. The case retains the modeled eccentric right proximal ICA plaque and ipsilateral velocity findings. The left chapters keep their separate normal artery gates. The original case and comparison plates remain available through ordinary playback. [Compact visit](visit.json) · [Plaque ports](../../../../models/carotid_plaque_z_anatomy/README.md)

| Saved anchor | Original | Registered |
| --- | ---: | ---: |
| Residual AP, transverse and long axis | 2.7 mm | 2.70 mm at RAS Z 1496.112 mm |
| Unaffected ICA AP just past the deposit, transverse and long axis | 6.1 mm | 6.09 mm at RAS Z 1501.700 mm |
| Right PW before, at and just beyond the narrowing | 94/27, 207/67, 122/39 cm/s | Same modeled velocity anchors at RAS Z 1490.15, 1496.112 and 1502.25 mm |
| Right distal CCA and highest qualified right ICA | 72 and 207 cm/s PSV | Same modeled values, giving the right ICA/CCA ratio of 2.88 |

The separate right distal cervical ICA at Z 1548.31 mm supplies a farther PW spectrum. The shorter AP reference measures the unaffected artery just past the deposit. The two diameter anchors give about 56% modeled reduction. The long-axis grayscale confirms the same caliper lines and the continuous residual lumen. The registration checks compare each endpoint individually and keep both side-specific ratios within this visit. Directional color and the modeled waveform phase are proposed exceptions for lead review. Accuracy and physical gates (`accuracy.json`, historical)

## Replay

Use the [shared carotid authoring frame](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid_base.py), the verified 5C-2 local bundle and its pinned native extraction. Use repository Python 3.12 with NumPy, SciPy, scikit-image and Pillow. Add the directories to `PYTHONPATH` in the shown order. Use a fresh bundle for comparison evidence.

```sh
study=experiments/ultrasound-sweep
wave5c="$study/worked_slicer/visits/wave-5c"
export PYTHONPATH="$wave5c:$study/carotid-survey:$study:sites/anatomy-gallery/tools${PYTHONPATH:+:$PYTHONPATH}"
python "$wave5c/carotid-plaque/author.py" "$PLAQUE_BUNDLE" --visit "$PLAQUE_BUNDLE/replayed-visit.json"
```

The authoring recipe records the exact confirmations from Python and the runtime slicer. The assembler verifies the approved atlas namespace and checks the new anatomy against its governed export. The missing-mesh probe blocks the plaque jet while the unaffected reference stays available, then retries the jet with the same saved position.
