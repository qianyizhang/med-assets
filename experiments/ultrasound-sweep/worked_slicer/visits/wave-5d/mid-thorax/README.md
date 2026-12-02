# Worked 20-week thorax and cardiac views

The three modeled visits share the same fetal thoracic anatomy. The opt-in replay provides 25 acquisitions, including four alternate left and right outflow and three-vessel views in the limited visit. Each stops at its frozen frame 8 or cardiac M-mode frame 38.

| Acquisition | Evidence |
| --- | --- |
| Lungs and diaphragm | The saved cut resolves both pulmonary envelopes and the separate inferior diaphragm. |
| Four-chamber view | The four individual chamber surfaces and nearby ossification centers are visible. The fitted adult-derived exterior gives the orientation of the leftward apex in 3D. |
| Ventricular outflows | In the unobscured views, the modeled left ventricular and aortic sections overlap, as do the right ventricular and pulmonary sections. This is geometric proximity in authored anatomy. |
| Three-vessel views | The aortic, pulmonary, and caval profiles are separate at the saved 3VV section. The 3VT crop also shows the tracheal reference. |
| Limited original and repeat | All eight preserve an incomplete profile. The repeat beams differ from the original by 23–33°. Clear fetal tissue and the occulted target were sampled in both display modes. Removing the mask restores target echoes. |
| Cardiac M-mode | All three visits resolve 144 bpm from three cycles in 1.25 s. The governed ventricular interface follows the signed trace and passes off-heart, wrong-depth, dark, and missing-part controls. |

The worst visible bidirectional contour p95 is 0.29 mm on the limited LVOT repeat away from its saved stop. The worst raw p95 is 0.23 mm. The independently projected moving interface agrees with the registered signal within 0.012 mm, with a signed excursion of about −0.18 to +4.41 mm. The physical gate uses the sampled ray 0.1 mm left of the frozen nominal center because the nearest display column to the nominal ray can miss the steep ventricular rim. The moved interface lies inside the native modeled cardiac envelope. The full-heart anterior boundary is outside the frozen localized motion reach and the atlas-derived exterior serves situs orientation.

The [native mid-trimester donor](../../../../../../models/pregnancy_mid_ultrasound/README.md) supplies the chamber, vessel, lung, and diaphragm shapes in maternal RAS. A [denser pulmonary export](../../../../../../models/pregnancy_mid_thorax_outflow/README.md) recovers a grazing section at limited frame 6 of the 3VT repeat, with raw p95 of 0.078 mm. That cut is fully shadowed. The other governed cardiac ports retain their original geometry. The B-mode crop and projected contact use the common mid-trimester transform once.

## Replay

Use Node 24 and the pinned study environment. The [common source extractor](../../../mid-frozen.mjs) reads the Wave 5B manifest and portable player. The [pose generator](../../../mid_pregnancy.py) binds each frozen crop to the governed maternal torso.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
export OMP_NUM_THREADS=1
uv run python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-thorax/build.py \
  "$WAVE_5D_BATCH_BUNDLE/frozen" "$WAVE_5D_BATCH_BUNDLE"
```

The recipe writes the three visit fragments into the bundle's `thorax/` directory with contour, signal, and shadow evidence. It uses the pregnancy renderer's actual cut and signal code for the CPU runs. The stage gate verifies the combined overlays in Chromium.
