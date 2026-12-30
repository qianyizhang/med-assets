# First-trimester normal pregnancy · Wave 5D opt-in visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

All 15 chapters reopen their original saved planes. The modeled impression describes one fetus at 12 weeks 3 days with cardiac activity and NT 1.5 mm. The registered report depends on the saved views and their required structures. The original pregnancy case and ordinary playback remain part of the Wave 5B baseline.

| Saved chapter | Frame | Registered evidence |
| --- | ---: | --- |
| `plurality` | 8 | One fitted fetal exterior in the native cavity, with the placenta and uterus. |
| `crl` | 8 | The local crown and rump fit reaches the original landmark coordinates. The corrected BMUS formula `8.052 × √(1.037 × CRL) + 23.73` rounds the measured 60.0 mm to 87 days, or 12 weeks 3 days. |
| `nt` | 8 | The original ruler crosses 1.5 mm of modeled fluid. The posterior skin borders the fluid and the separately governed amnion starts 6.08 mm beyond the skin on the same line. |
| `first-mmode` | 38 | The M-line crosses the registered fetal cardiac interface. Three modeled cycles in 1.20 seconds yield 150 bpm. A line displaced 6 mm misses the interface. |
| `axial-head`, `first-profile` | 8 | Calvarium, falx and choroid plexuses in the head plane, and the calvarium and nasal bone on the profile. |
| `first-abdomen`, `first-bladder`, `first-cord` | 8 | The stomach, fetal bladder and cord have distinct labels. In the [registered Guides study](../../../../records/campaigns/ultrasound-guides-repair-campaign/results.md#model-decisions), the stomach and bladder still share space. The native cord and fitted fetal wall overlap by 2.10 mm on the saved insertion line. |
| `first-spine`, `limb-0` through `limb-3` | 8 | Governed spinal echoes and four external limb contours. The right-arm cut (`limb-0`) misses the elbow and produces two disconnected sections. Its original part list omits the cord. See the [registered comparison](../../../../records/campaigns/ultrasound-occupancy.md). |
| `first-placenta` | 8 | The native posterior placenta, cavity and uterine wall, with the separately registered cervical canal and its internal opening. |

Every transabdominal pose seats on the exact r03 maternal torso along the saved central ray. The acquisition plane, crop and fetal measurement coordinates remain fixed. The canal reuses the exact [first-trimester limited export](../../../../models/pregnancy_first_limited_ultrasound/asset.record.json) in its unscaled maternal frame. The modeled internal opening lies on the saved plane and is within 0.20 mm of the independently sampled authored cavity contour. The independently sampled authored contour p95 stays within 0.10 mm, below the 0.5 mm gate. Each CRL and NT endpoint stays within 0.001 mm of its authored marker. The M-mode trace preserves the frozen harmonics, re-zeroed at the saved phase, and moves the modeled cardiac interface by −0.18 to +4.41 mm. The shifted interface stays within the fetal exterior and aperture. The scoped procedural-motion and signal-measurement exceptions remain proposed for lead approval.

## Replay

Use Node 24 and the pinned Python 3.12 ultrasound environment. Supply the Wave 5B manifest and its verified portable `ultrasound-player`, or a cumulative portable player containing its exact pinned ordinary routes. Choose a fresh bundle output.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools:${PYTHONPATH:-}"
python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-first-normal/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PLAYER" "$FRESH_BUNDLE/normal" \
  --visit "$FRESH_BUNDLE/replayed-visit.json"
```

Compare `replayed-visit.json` with [visit.json](visit.json). The accuracy receipt (`accuracy.json`, historical) records the frozen grayscale and label fingerprints, probe placements, contours, calipers, and cardiac gate checks. [Surface replay](../../../../models/pregnancy_first_normal_worked/README.md#replay) verifies the case-specific ports separately.
