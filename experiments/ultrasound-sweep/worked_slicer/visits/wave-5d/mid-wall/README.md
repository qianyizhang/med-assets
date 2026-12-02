# Mid-trimester abdominal and maternal chapters

This slice supplies 25 saved chapters across the normal, abnormal and limited mid-trimester visits. All use the frame-8 chapter links and the same governed maternal probe exterior. The normal and limited fetal insertion retain the intact control. The abnormal transverse and sagittal acquisitions show the open ventral neck, surrounding membrane, herniated bowel and apical cord as separate structures. Posterior insertion follows the cord into the placenta.

| Check | Local replay |
| --- | --- |
| Authored sections | All 25 saved chapters pass. Largest contour p95 is 0.152 mm. |
| Open ventral neck | The transverse inner-rim caliper reads 15.0 mm. Separate tip errors are 0.0014 and 0.0015 mm. |
| Lesion visibility | All four frozen material anchors hit their corresponding mesh sections at frames 6–10 in both planes. |
| Selected maternal-depth fluid line | The registered native clear span reads 47.8 mm in the normal and limited visits and 47.9 mm in the abnormal visit. Separate caliper tip errors are at most 0.103 mm against the independent continuous source fields. |
| Native context | Same-frame kidney, renal pelvis, fetal bladder, umbilical arteries, placenta, cavity, uterus, internal os and maternal bladder use governed ports. The cord uses a denser replay for its terminal sections. |

The saved lesion sampler assigns an “abdominal wall defect” label within the neck. That label describes the opening. Its fluid-class B-mode echo has zero opacity in the locator, while the actual wall rim and fetal surface leave the opening unobstructed. Use the skin, membrane, bowel and cord ports to inspect the physical relationships.

The ordinary case records retain the original modeled 45 mm line. That line begins in uterine tissue and intersects fetal tissue. The registered chapter uses a neighboring clear line in the same saved plane, with all native boundary and context meshes visible. A 3.0 mm anterior crop extension reveals the near fetal interface. The probe seat, beam, plane and posterior crop edge keep their original coordinates. The interval ends at the far uterine interface. Its immediate neighboring lines, one display pixel either way, also retain uninterrupted fluid spans with at least 1 mm of display margin.

The alternate is a selected vertical line. Identifying the deepest pocket across the complete modeled cavity remains unresolved. That claim would require a broader registered scan demonstrating continuous anatomy, both bounding interfaces and a supported global maximum.

## Replay

Use the pinned Wave 5 Python 3.12 and Node 24 ultrasound environments. Replay the original mid-trimester tracks and the native maternal contact poses.

```sh
STUDY=experiments/ultrasound-sweep
VISIT="$STUDY/worked_slicer/visits/wave-5d/mid-wall"
mkdir -p "$BATCH_BUNDLE/frozen" "$BATCH_BUNDLE/wall"
for kind in normal abnormal limited; do
  node "$STUDY/worked_slicer/mid-frozen.mjs" "$WAVE_5B_MANIFEST" \
    "$WAVE_5B_PORTABLE/ultrasound-player" "$kind" > "$BATCH_BUNDLE/frozen/$kind.json"
  python -m worked_slicer.mid_pregnancy "$BATCH_BUNDLE/frozen/$kind.json" \
    "$BATCH_BUNDLE/frozen/$kind-poses.json"
done
python "$VISIT/dvp_audit.py" "$BATCH_BUNDLE/frozen" "$BATCH_BUNDLE/wall/dvp-audit.json"
python "$VISIT/build.py" "$BATCH_BUNDLE/frozen" "$BATCH_BUNDLE"
python "$VISIT/verify_fit.py" "$BATCH_BUNDLE/wall"
node "$VISIT/verify_playback.mjs" "$BATCH_BUNDLE/wall"
```

The [owner package](../../../../../../models/pregnancy_mid_wall_worked/README.md) replays the fitted meshes. The [anchor receipt](anchors.json) retains the exact dispatch witnesses from the original sampler. The three generated fragments include each assigned chapter's contour and caliper checks. Use the study's PyMeshLab 2025.7.post1 and place the repository's assetkit executable on PATH for fitted-port replay, identity and topology checks. The CPU playback checks both rendered tissue and the same ruler tips. Assembly and browser acceptance run at the full stage gate.
