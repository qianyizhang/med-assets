# Third-trimester growth · Abnormal visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Eight chapters reopen as registered acquisitions at their original saved frame numbers. The fluid chapter remains on ordinary playback at frame 8. The composite impression remains with the ordinary report because the registered geometry does not support the fluid finding.

| Evidence | Registered result |
| --- | --- |
| Presentation and anterior placenta | The lower calvarium, cervical canal and bladder retain the native maternal frame. Every active chapter uses the exact HRA-derived r04 placenta for 3D, B-mode and tissue labels. The neighboring cuts use the same port. |
| Head, abdomen and femur | 279.0 mm HC, 239.0 mm AC and 55.0 mm FL. Both circumference boundaries close. The fetal shaft endpoints exclude the epiphyses. |
| Interval growth | The live Hadlock result uses the three registered measures. It reads 1294 g at 32 weeks and 1130 g at 28 weeks. |
| Primary and repeat arterial samples | Frame 42 at node 6 and node 8 records four complete cycles over 1.68 seconds. The registered samples are 6.49 mm apart. Their beam angles are 54.61° and 55.48°. They yield peak values of 44 and 43 cm/s and modeled end-diastolic velocity of 0 cm/s. |
| Held fluid | A survey of the actual saved frame 8 cut finds a clear 33.24 mm span within the visible registered cavity. The original case specifies 17 mm. Reopen after qualifying a coherent same-case reduced-fluid variant and a supported survey maximum with matched B-mode and 3D endpoints. |

The head crop extends to 104 mm in depth about the same original saved target. The original 79.56 mm depth clips the 98.86 mm head ellipse. The beam, plane and physical probe seat stay fixed. The interval-growth chapter displays the same intact fitted outline. The arterial chapters use new seated rays to isolate the arterial lumen. The original repeat site at node 12 lies inside the r04 placenta. Node 8 is a separate free-loop site. The independently qualified waveform scope remains proposed for lead review.

The [biometry package](../../../../models/pregnancy_late_abnormal_worked/README.md) and [artery package](../../../../models/pregnancy_late_free_loop_artery/README.md) bind authored and native inputs separately. The original case, baseline records and ordinary playback retain their source findings.

## Replay

Use Wave 5 Python 3.12, PyMeshLab 2025.7.post1, Node 24 and the project’s `assetkit` executable. Replay the frozen source and build in a fresh bundle.

```sh
STUDY=experiments/ultrasound-sweep
VISIT="$STUDY/worked_slicer/visits/wave-5d/pregnancy-late-abnormal"
mkdir -p "$BATCH_BUNDLE/frozen" "$BATCH_BUNDLE/ua" "$BATCH_BUNDLE/abnormal"
node "$STUDY/worked_slicer/mid-frozen.mjs" "$WAVE_5B_MANIFEST" \
  "$WAVE_5B_PORTABLE/ultrasound-player" abnormal late > "$BATCH_BUNDLE/frozen/abnormal.json"
python -m worked_slicer.mid_pregnancy "$BATCH_BUNDLE/frozen/abnormal.json" \
  "$BATCH_BUNDLE/frozen/abnormal-poses.json"
python models/pregnancy_late_free_loop_artery/rebuild.py "$BATCH_BUNDLE/ua/replay-exports" \
  > "$BATCH_BUNDLE/ua/artery-geometry.json"
python "$VISIT/ua_steering.py" "$BATCH_BUNDLE/frozen/abnormal.json" "$BATCH_BUNDLE/ua"
python "$VISIT/build.py" "$BATCH_BUNDLE/frozen" "$BATCH_BUNDLE" "$PLACENTA_28_ROW_CSV" \
  --visit "$BATCH_BUNDLE/replayed-visit.json"
python "$VISIT/verify_fit.py" "$BATCH_BUNDLE/abnormal" --visit "$BATCH_BUNDLE/replayed-visit.json"
cmp "$VISIT/visit.json" "$BATCH_BUNDLE/replayed-visit.json"
```

The builder checks the complete frozen placenta comparison before replaying the saved sections. The local evidence includes exact contour and endpoint comparisons, material identities, the frame-8 fluid hold, native arterial containment, and CPU tests for complete and unavailable signals. Browser playback and timing belong to the assembled stage gate.
