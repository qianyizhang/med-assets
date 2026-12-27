# Early pregnancy of unknown location

Run the [historical builder](https://github.com/qianyizhang/med-assets/blob/5af68c199e870b62150b834400df795bb250399d/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-limited/build.py) from checkout `5af68c19` with the original Wave 5B inputs. The current tree retains the visit declaration for review.

Open the six ordinary frame-8 stops on the Wave 5D overlay. Locate the bladder and uterus transabdominally, then examine the empty endometrial cavity from the vaginal canal. Compare the unobscured left ovary with both right adnexal approaches. The oblique repeat reveals more ovary and retains a blind spot. The saved impression remains pregnancy of unknown location with limited right adnexal assessment. No dating or rate measurement is available.

| Saved chapter | Worst visible contour p95, frames 6–10 | Evidence |
| --- | ---: | --- |
| Transabdominal uterine orientation | 0.04 mm | Bladder and cavity in the native pelvis |
| Transvaginal uterine cavity | 0.04 mm | Empty endometrial cavity, internal contact |
| Left adnexal sweep | 0.20 mm | 4,869 of 4,869 ovarian pixels exposed |
| Right adnexal sweep | 0.21 mm | 813 of 4,677 ovarian pixels exposed |
| Right adnexa · repeat oblique window | 0.04 mm | 1,625 of 4,433 ovarian pixels exposed |
| Cul-de-sac and cervix | 0.07 mm | Posterior survey without a modeled fluid collection |

The pixel counts are frame-8 comparisons against the same acquisitions with the acoustic mask disabled at the frozen 280 × 160 sampling size. Across all 17 frames of each adnexal approach, the continuous ovarian field and the frozen sampling agree on the number of exposed pixels. The two right chapters carry a proposed acoustic-phenomenon exception. Independent 0.05 mm cut sampling tests the unshadowed contours and the acquired portions separately with a 0.5 mm p95 limit. All six chapters withhold endpoint measurements.

The [limited model](../../../../models/pregnancy_early_limited_ultrasound/README.md) owns the case-specific uterus, cavity and vaginal canal. The ovaries and follicles come from the [normal early Worked package](../../../../models/pregnancy_early_normal_worked/asset.record.json). The right ovary and follicles place the left source meshes 78 mm to the right. The visit reuses the governed [exterior](../../../../models/pregnancy_early_ultrasound/README.md) and [bladder](../../../../models/pregnancy_early_ultrasound_context/README.md). The frozen posterior survey's schematic probe origin falls inside the cervix in the continuous native model. The overlay seats its physical probe on the canal wall along the same beam. It keeps the B-mode crop and axes of each saved frame. Every endocavitary contact clears the uterus.

## Replay

Use Node 24 and the study environment named by the model owner. Run from the repository root with the [exact Wave 5B manifest and portable player](../../../../records/campaigns/ultrasound-refinement/wave-5b/README.md). Recover the historical Worked receipt directly from Git. The owner package has a separate mesh replay command.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
mkdir -p "$WAVE_5D_BATCH_BUNDLE"
git show 7f6ccef1:experiments/ultrasound-sweep/gallery-worked/receipt.json > "$WAVE_5D_BATCH_BUNDLE/wave-5b-worked.json"
uv run python experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-limited/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" "$WAVE_5D_BATCH_BUNDLE" \
  --visit "$WAVE_5D_BATCH_BUNDLE/replayed-visit.json" --worked-receipt "$WAVE_5D_BATCH_BUNDLE/wave-5b-worked.json"
```

The recipe validates the source routes against the independently pinned manifest. Compare the replayed parts and acquisition with [visit.json](visit.json). Check `limited/authored-accuracy.json` against `verification.referenceReplaySha256` and `limited/shadow-witness.json` against the issued acoustic-window SHA-256. The batch bundle also contains the runtime cuts. The declaration names two missing-mesh checks for the browser gate. The underlying anatomy and acoustic signal are modeled teaching evidence.
