# 5D-3 · Mid-trimester anatomy

Three modeled 20-week visits cover 104 ordinary saved acquisitions. Each registered chapter uses the native maternal frame. The three compact declarations join disjoint task fragments with one common transform and fitted probe seat. The 104 original probe trajectories reproduce against the governed maternal surface. Mid-trimester measurement extensions use new routes and retain the earlier pregnancy runtime bytes. [Dispatch and frame](README.md#5d-3--mid-trimester-dispatch)

Astra High passed 103 registered chapters and the one exact ordinary hold. All 38 new exports passed the four-axis review. The worst independent continuous contour p95 was 0.251 mm and the largest individual ruler endpoint error was about 0.10 mm. [Independent review](../../../../.artifacts/wave-5d-bundles/batch-3/independent/review.json)

## Biometry, limbs and fetal heart

- Independent continuous references verify the head, abdomen and femur measurements where usable. The three head crops deepen along the same plane from 51.7 mm to about 65–68 mm. The limited abdomen crop deepens from 50.3 to 53.1 mm. Probe seats, scan centers and axes stay fixed. The full rendered outer contour must be visible before a circumference is assigned. [Biometry recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-biometry/README.md)
- `pregnancy-mid-abnormal/biometry-abdomen` retains the ordinary frame-8 playback. The frozen 146 mm ellipse crosses sac membrane or space on its anterior arc. Reopen with an independently traced, closed, usable abdominal contour in the same case while preserving the omphalocele. [Exact arc samples](../../../../.artifacts/wave-5d-bundles/batch-3/biometry/abnormal-ac.json)
- The longitudinal limb views preserve side-specific external landmarks and the actual paired distal shafts. In the right arm, the second shaft is visible in an adjacent frame. Its chapter points to that sweep evidence instead of claiming both cut the saved plane. [Biometry recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-biometry/README.md)
- Two inherited left-foot face pairs cross near one shared vertex. The Worked variant replaces only that folded local fan. Its neighboring cuts passed, and its retained vertices and the exact standalone donor retain their original coordinates. [Left-foot repair](../../../../.artifacts/wave-5d-bundles/batch-3/biometry/left-foot-repair.json)
- `mid-mmode` in the normal, abnormal and limited cases proposes procedural motion and signal measurement for the sampled ventricular interface. The registered interface resolves on a beam 0.1 mm left of the original nominal center, at frame 38. Three visible cycles yield 144 bpm in 1.25 s. Off-interface, shadowed and missing anatomy cases withhold the readout. The isolated motion qualifies the M-line interface within the authored cardiac envelope. Whole-heart chamber interaction remains outside this scope. [Thorax recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-thorax/README.md)
- In `pregnancy-mid-limited`, `lvot`, `rvot`, `3vv`, `3vt` and each exact `-repeat` propose an acoustic phenomenon. All eight measured masks hide a decisive target. The distinct repeat geometry and mask-removal controls support the restricted impression. [Thorax recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-thorax/README.md)

## Omphalocele and maternal landmarks

The transverse wall opening measures 15.0 mm between its real visible inner rims. It remains open in 3D. The closed membrane covers the continuous herniated bowel, with the altered cord attached at the apex and continuing into the distal cord. In the saved transverse overlay the blue region denotes fluid in the opening. The circumferential opening wall, membrane, bowel and cord remain separate. The 40 original tissue anchors fall inside their exact fitted surfaces at frames 6–10 in both transverse and sagittal acquisitions. [Wall recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-wall/README.md) · [Relationships](../../../../.artifacts/wave-5d-bundles/batch-3/wall/relationships.json)

Whenever the abnormal locator shows the full fetal exterior or cord, it uses the same open-wall body, sac, bowel, membrane and apical cord. A local B-mode section may use an unchanged exact port elsewhere in the same case. The opening ruler rejects an intact-looking cap over the otherwise valid geometric rims.

The broad normal and limited impressions require the complete set of their registered survey evidence. A missing noncardiac port, such as the kidney, withholds those impressions while unrelated measured chapters remain visible. The abnormal impression requires both registered wall-defect acquisitions.

The ordinary vertical fluid ruler crosses native uterine and fetal tissue. The registered visits acquire a nearby clear line in the same saved plane and deepen the crop by 3 mm while keeping the probe, beam and axis fixed. Both tips come from visible fluid–tissue interfaces and the gold 3D ruler uses those same points in maternal RAS. Neighboring rays clear the crop margin and preserve the uninterrupted span. This qualifies the selected vertical pocket. The wider-cavity deepest-pocket search remains open for lead disposition. [Native and original-line audit](../../../../.artifacts/wave-5d-bundles/batch-3/wall/dvp-audit.json) · [Independent source-line conflict](../../../../.artifacts/wave-5d-bundles/batch-3/independent/pocket.json)

| Visit | Ordinary modeled ruler | Registered selected line |
| --- | ---: | ---: |
| Normal and limited | 45.0 mm | 47.8 mm |
| Abnormal | 45.0 mm | 47.9 mm |

## Replay

Run the pinned Node 24 and Python 3.12 ultrasound environments from the repository root. Use the exact packed Wave 5B manifest and its verified portable `ultrasound-player` directory. `KIND` is `normal`, `abnormal` or `limited`. The three group recipes above recreate their fragment files from the common crop and contact fixture.

```sh
node experiments/ultrasound-sweep/worked_slicer/mid-frozen.mjs \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PLAYER" "$KIND" > "$BUNDLE/frozen/$KIND.json"
python -m worked_slicer.mid_pregnancy "$BUNDLE/frozen/$KIND.json" "$BUNDLE/frozen/$KIND-poses.json"
# Replay the biometry, thorax and wall fragments from their linked recipes.
python -m worked_slicer.assemble_mid "$BUNDLE" "$KIND" "$FRESH_VISIT"
```

## Exact verification

Pinned Chromium at 1280 × 800 and DPR 1 reopened all saved chapters. All displays, report links and recoveries passed. The idle-mode p95 reached at most 9.5 ms and the maximum was 10.3 ms. The abnormal AC chapter replayed its ordinary frame 8, and all three unrelated browser controls passed. Independent missing kidney and membrane checks confirmed that the affected impressions withheld and recovered at the same saved frame. [Pinned browser](../../../../.artifacts/wave-5d-bundles/batch-3/accepted-candidate/verification/browser.json) · [Independent review](../../../../.artifacts/wave-5d-bundles/batch-3/independent/review.json)

| Verified artifact | SHA-256 |
| --- | --- |
| Stage route index, 8,171 frozen and 189 additive routes | `79656e43605e045d4142797cd0b43eeea2c5c55f2a748f3843bdcebd116e43f8` |
| Stage overlay receipt | `9074033a7223b4353a9a83fc402e7bb22f54f2e26f66da1325719bde63d6ebcc` |
| Stage verification receipt | `eb13b0be2d4351ac24053b19c9adc2c698946fd94142053c0660cc821cb62ab2` |
| Astra High review and advance verdict | `b04279b2150cc647f76ea1acacc8a11c3bf64915d883b1113e1983e2a71ce805` |
| Cumulative route index | `5b93c0e738b5907cccc8e799b26d6f713baca226f06406bb178864ce63ca8145` |
| Cumulative overlay receipt | `a0485d3c55b7955943c82f8724644a8519cad6688e026d80847cad17c26e4a2b` |
| Cumulative verification receipt | `bcd569939384a0af428c70bd74bdcf49d027b237244d095cc63d0c9bbde0c66b` |

Indexed offline, hydrated payload integrity and AssetKit tests passed. [Offline](../../../../.artifacts/wave-5d-bundles/batch-3/offline.log) · [Payload integrity](../../../../.artifacts/wave-5d-bundles/batch-3/payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5d-bundles/batch-3/assetkit-tests.log)
