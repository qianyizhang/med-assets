# First-trimester scan with an unobtainable nuchal measurement

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Use the neutral frame-8 dating view to measure crown–rump length before comparing the two failed nuchal acquisitions. The final report preserves a single fetus dated to 12 weeks 3 days with cardiac activity and an incomplete NT assessment. The registered nuchal fluid, posterior skin, and amnion remain separately inspectable in 3D.

| Acquisition | Saved finding | Independent evidence |
| --- | --- | --- |
| Neutral midsagittal CRL | 59.0 mm and 87 days by the BMUS-corrected curve | Rump error 0.007 mm and crown error 0.015 mm |
| Initial nuchal attempt | NT withheld | Plane is 21.8° oblique. Both focal boundaries lie in the shadow. |
| Position-change nuchal repeat | NT withheld | Plane steers to −25.2°. Both focal boundaries remain shadowed and the projected skin and amnion overlap by 0.49 mm. |
| Fetal cardiac activity | Frame 38 gives 150 bpm | Three cycles in 1.20 s. Off-heart, wrong-depth, dark, and missing-heart controls withhold the rate. |
| Anatomic survey | Separate skull, midline, choroid plexuses, stomach, bladder, spine, limbs, cord, placenta and internal os | Worst visible bidirectional contour p95 is 0.089 mm across the 16 saved and neighboring sections. |

The two shadow witnesses check that disabling the same acquisition masks restores signal at independently sampled tissue points. The signed cardiac interface travels approximately −0.17 to +4.39 mm and stays inside the fitted fetal silhouette. Both cord ends and the internal os have independent anatomical anchor checks. Proposed exceptions cover the two acoustic masks and the single modeled M-mode sequence.

The frozen `playable-chapters.js` stores the 59 mm dating mark, but the scaled native fetal zero surface spans about 61.4 mm on that line. The [case-specific fit](../../../../models/pregnancy_first_limited_ultrasound/README.md) aligns the two physical endpoints for the overlay. The saved B-mode axes and crops are preserved. The probe contacts are seated on the exact governed maternal torso. The frozen limb observations in `playable-chapters.js` refer to paired distal shafts. The overlay captions follow each external limb and joint because the 12-week source supplies continuous limb envelopes.

## Replay

Use Node 24 and the study environment named by the [model owner](../../../../models/pregnancy_first_limited_ultrasound/README.md). Run from the repository root with the pinned Wave 5B manifest and portable player.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
uv run python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-first-limited/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" "$WAVE_5D_BATCH_BUNDLE"
```

The recipe rebuilds [visit.json](visit.json) and writes `limited/authored-accuracy.json`, `limited/shadow-witness.json`, and the runtime section evidence into the supplied batch bundle. The independent stage gate owns browser acceptance and scan timing.

### Current placement replay

Use the same [exact Wave 5B manifest and portable player](../../../../records/campaigns/ultrasound-refinement/wave-5b/README.md) with the current builder. Include `sites/anatomy-gallery/tools` on `PYTHONPATH`. Supply `--worked-receipt "$WAVE_5B_WORKED_RECEIPT"` for the exact historical receipt and `--visit "$WAVE_5D_BATCH_BUNDLE/first-limited-visit.json"` for scratch output. The replay compares the placed meshes against the authored contours and checks the existing CRL, shadow and M-mode gates.
