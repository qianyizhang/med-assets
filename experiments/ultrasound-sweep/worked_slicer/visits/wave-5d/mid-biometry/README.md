# Mid-trimester biometry, head, spine and limbs

These fragments supply 53 registered chapters across the normal, abnormal and limited mid-trimester opt-in visits. Each registered acquisition uses its original saved frame 8. The shared 20-week registration owns the maternal probe geometry and the full visits own their reports.

| Visit | Saved BPD | Saved HC | Saved AC | Saved FL |
| --- | ---: | ---: | ---: | ---: |
| Normal | 47.0 mm | 178.0 mm | 153.0 mm | 33.0 mm |
| Abnormal | 46.0 mm | 173.0 mm | Held | 32.0 mm |
| Limited | 48.0 mm | 180.0 mm | 156.0 mm | 34.0 mm |

The measurements derive from calibrated closed sections and two endpoints on each ruler line. The contour reference integrates the exact authored ellipse independently of the sliced mesh. The original head crop clipped both ends of the circumference in depth. The registered head displays expand from 51.68 mm to 67.55 mm (normal), 65.44 mm (abnormal), and 67.89 mm (limited). The limited AC display expands from 50.32 mm to 53.12 mm. These corrections preserve the physical probe contact, scan center and axes while extending the acquired depth to expose the entire outline. The brain, face and segmented spine bind the native authored ports. Hands and feet use separate right and left digit ports. The Worked left foot repairs a folded toe face fan inherited from the accepted donor. [Local repair and neighboring cuts](../../../../../../.artifacts/wave-5d-bundles/batch-3/biometry/left-foot-repair.json) In `limb-0`, one right forearm shaft intersects the saved plane and both appear at frame 9. The other three saved limb views show both shafts at frame 8.

The abnormal `biometry-abdomen` remains on its ordinary saved route. The unchanged source places the saved 146 mm measurement ellipse across the modeled omphalocele. The direct frozen sampler classifies its anterior 78°–102° arc as sac membrane or sac space. Reopen the registered AC when a closed abdominal skin contour can be acquired and qualified while preserving the lesion. [Exact frozen samples](../../../../../../.artifacts/wave-5d-bundles/batch-3/biometry/abnormal-ac.json)

## Replay

Use Node 24 and the pinned Python 3.12 ultrasound environment. `WAVE_5B_MANIFEST` and `WAVE_5B_PLAYER` name the verified manifest and portable `ultrasound-player`. Use fresh frozen and fragment directories. From the repository root, repeat the three commands for `normal`, `abnormal` and `limited`.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools:${PYTHONPATH:-}"
node experiments/ultrasound-sweep/worked_slicer/mid-frozen.mjs \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PLAYER" "$KIND" > "$FROZEN/$KIND.json"
python -m worked_slicer.mid_pregnancy "$FROZEN/$KIND.json" "$FROZEN/$KIND-poses.json"
python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-biometry/build.py \
  "$KIND" "$FROZEN" "$WAVE_5B_PLAYER" "$FRAGMENTS"
```

Each fragment records the registered uses, independent contour and endpoint gates, saved image fingerprints and affected/healthy pairs for missing-mesh tests. [Surface replay](../../../../../../models/pregnancy_mid_biometry_worked/README.md#replay) verifies the reusable variants separately.

For the local repair witness, add PyMeshLab 2025.7.post1 to the same environment and run `verify_foot_repair.py` with the batch directory. It reproduces the donor intersections and verifies the repaired shell and frames 6–10 across all three visits.
