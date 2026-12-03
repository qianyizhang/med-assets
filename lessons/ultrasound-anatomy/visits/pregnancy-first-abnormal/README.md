# First-trimester visit · Increased nuchal translucency

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The 15 Wave 5D chapters reopen at the original saved links. The modeled singleton has a 62.0 mm crown–rump length, corrected BMUS dating of 88 days, a 4.5 mm midsagittal NT and cardiac activity at 150 bpm. The [fitted owner](../../../../models/pregnancy_first_abnormal_ultrasound/README.md) traces the governed fetal profile, native maternal anatomy, amnion and the case-specific parts.

| Saved evidence | Registered result |
| --- | --- |
| Dating, frame 8 | The visible fitted crown and rump yield 62.0 mm and 88 days. |
| Nuchal profile, frame 8 | The posterior skin starts at the outer fluid boundary. The separate amnion starts 3.10 mm farther along the saved beam than the posterior skin's outer edge. The fluid caliper excludes the skin thickness and the amnion. |
| Cardiac activity, frame 38 | The M-line samples the visible modeled interface and reads three cycles in 1.20 s. Its signed motion stays within the fetal outline. The two signal-related exceptions are proposed for lead review. |
| Other saved sections, frame 8 | Fetal number, head landmarks, stomach, bladder, cord insertion, profile, spine, four limbs, posterior placenta and internal os retain their original chapter frames and planes. |

The largest saved authored contour p95 is 0.299 mm. Each limb chapter shows its own right or left arm or leg envelope within the whole-body pose. Their saved contour p95 values are at most 0.036 mm. The shared, unscaled cervical canal uses the same maternal frame, with a 0.024 mm contour p95 and a visible internal os at frame 8. The CRL tip errors are 0.0002 and 0.0034 mm. Both NT tip errors are below 0.001 mm. These comparisons use each authored tissue model in its original saved crop. The ordinary grayscale and label identities remain pinned separately.

## Replay

Use the Wave 5 Python 3.12 environment, Node 24, the exact Wave 5B manifest, and its portable player. Add PyMeshLab 2025.7.post1 and put the project’s `assetkit` executable on `PATH` for the topology and port checks.

```sh
VISIT=experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-first-abnormal
python "$VISIT/build.py" "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" \
  "$BATCH_BUNDLE" --visit "$BATCH_BUNDLE/first-abnormal-visit.json"
python "$VISIT/verify_fit.py" "$BATCH_BUNDLE/abnormal"
cmp "$VISIT/visit.json" "$BATCH_BUNDLE/first-abnormal-visit.json"
```

The local bundle stores the exact saved record and frame samples, contour and measurement checks, native port checks and the CPU mode-availability checks. The NT checks withhold the measurement when the plane is oblique or when the loaded skin or amnion departs from its saved boundary. Browser playback, failure recovery and timing belong to the assembled stage gate.

### Current placement replay

Use the same [exact Wave 5B manifest and portable player](../../../../records/campaigns/ultrasound-refinement/wave-5b/README.md) with the current builder. Set `PYTHONPATH` to the repository root, `experiments/ultrasound-sweep` and `sites/anatomy-gallery/tools`. Write the rebuilt visit to the scratch bundle with `--visit`. Pass the maintained [visit declaration](visit.json) to `verify_fit.py --visit` to confirm the signed poses and cardiac depth using the placed source meshes. The regenerated editor output has a cardiac depth within 0.00000007 mm of that signed value.
