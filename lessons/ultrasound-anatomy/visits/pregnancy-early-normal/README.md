# Early normal pregnancy · Wave 5D opt-in visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Seven chapters reopen their ordinary saved planes. The modeled finding remains a single intrauterine pregnancy at 7 weeks with embryonic cardiac activity. The registered CRL is 9.987 mm and displays as 10.0 mm. The saved dating calculation uses `8.052 × √CRL + 23.73` and rounds to 49 days (7 wk 0 d). The M-line traverses the registered internal cardiac interface and the modeled trace yields 144 bpm over three cycles in 1.25 s. The report requires the registered localization, CRL and cardiac evidence. The two requested exceptions for the procedure and signal remain proposed for lead approval.

| Saved acquisition | Frame | Protected evidence |
| --- | ---: | --- |
| `ta-orientation` | 8 | Bladder window, anteverted uterine cavity, and intrauterine sac and rim. The probe touches the fitted seven-week exterior. |
| `tv-location` | 8 | Separately registered gestational sac, amnion, yolk sac and embryo. |
| `tv-crl` | 8 | The original two landmarks are coplanar, with each registered endpoint within 0.008 mm of its saved position. |
| `embryonic-mmode` | 38 | Both registered boundaries of the cardiac interface are within 0.002 mm of the authored sample chord. An M-line moved by 4 mm misses the cardiac interface. |
| `left-adnexa`, `right-adnexa` | 8 | The ipsilateral modeled ovary and two follicle volumes remain independently inspectable. |
| `posterior-pelvis` | 8 | The registered uterine and cervical surface crosses the saved posterior acquisition. The probe seats on the cranial canal boundary. |

The frozen 280 × 160 grayscale and label samples are hashed for all seven saved frames. The evidence compares the composed registered tissue masks with the old categorical samples, which were quantized on a 0.9 mm grid. The old amnion outline departs from the registered visible mask by up to 1.63 mm at p95. It separately checks mesh contours against the continuous authored fields at 0.075 mm sampling pitch. The largest independent contour p95 is 0.070 mm. The contours and movement in this visit are schematic. The modeled ovaries do not establish diagnostic tubal coverage.

The locator uses the same physical plane as the B-mode crop. The transabdominal central ray seats on the governed fitted skin. The transvaginal seats preserve the original planes. The posterior sweep seats on the exact governed [modeled canal](../../../../models/pregnancy_early_limited_ultrasound/asset.record.json) along each frozen beam. All 124 transvaginal seats clear the registered uterine surface, including 3.80 mm of clearance along the saved posterior beam. The internal probe positions are schematic. The M-mode procedure preserves the ordinary waveform shape, uses the saved phase as its zero of motion, and moves the internal interface along the beam. The whole recorded motion stays inside the embryo and acquired aperture.

## Replay

Run from the repository root with Node 24 and the pinned Python 3.12 ultrasound dependencies. `WAVE_5B_MANIFEST` names the build’s exact manifest. `WAVE_5B_PLAYER` is its verified `ultrasound-player` directory, or a cumulative portable player containing the same pinned ordinary routes. `FRESH_BUNDLE` names a new output root.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools:${PYTHONPATH:-}"
python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-normal/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PLAYER" "$FRESH_BUNDLE/normal" \
  --visit "$FRESH_BUNDLE/replayed-visit.json"
```

Compare `replayed-visit.json` with [visit.json](visit.json). The bundle retains the independent [accuracy receipt](../../../../.artifacts/wave-5d-bundles/batch-1/normal/accuracy.json), including both endpoint errors, categorical comparison, seven physical trajectories and the positive and off-interface M-line samples. The [surface package](../../../../models/pregnancy_early_normal_worked/README.md) independently replays its six case-specific ports.
