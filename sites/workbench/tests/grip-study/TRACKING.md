# One-step tracking check

## Decision · 2026-12-27

**Keep the current grip. The next-step check recovered five of the six prior regressions and both jumps disappeared. The remaining elevated breast slide missed by 7.53 px more than the current grip, and p95 step time exceeded the budget.**

| 332 paired cases | Current grip | Constrained | Next-step check |
| --- | ---: | ---: | ---: |
| Peak slip p50 / p90 (CSS px) | 1.18 / 25.78 | 0.86 / 26.18 | 0.72 / 25.78 |
| Peak at most 4 px | 232 | 231 | 235 |
| Cases outside paired limits | 0 | 6 | 1 |
| New jumps or reversals | 0 | 2 | 0 |
| Forward step p50 / p95 (ms) | 2.70 / 7.70 | 2.90 / 8.40 | 2.80 / 11.40 |
| Follow skin p95 (ms) | 6.80 | 7.40 | 15.00 |

The median gain of 0.458 px (38.8%) missed the 0.5 px minimum. The 90th percentile did not improve. The p95 cost increased 48%, exceeding the 25% allowance. Six cases improved peak slip by more than 2 px and one worsened by more than 2 px. The check met all named path limits. Fixed in space reproduced the first prototype exactly apart from timing.

The guard rejected 233 of 509 proposed corrections across 59 cases. Counts use the first repeat of each case, covering the out-and-back and release strokes together. Of 166 Follow skin cases, 79 triggered a forecast. No arm lost starting aperture support, exceeded the five-point paired face-loss threshold, violated pose constraints or failed a repeat or return. Maximum return error was below 0.01 px. Repeated release pixels within each arm matched exactly. Sampled support estimates simulated coupling. Timings measure forward solves on one machine and exclude rendering.

### Why the last case matters

On the 1440 × 900 elevated breast slide the checked and unchecked trajectories overlap. The check accepted both proposals in the first repeat. At 18 px of pointer travel the checked grip was closer to the cursor than the current grip (0.23 vs 1.18 px). The advantage reversed over the next three samples.

| Pointer travel (px) | 6 | 12 | 18 | 24 | 30 | 36 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current gap (px) | 0.32 | 0.41 | 1.18 | 3.29 | 3.82 | 5.33 |
| Both prototype gaps (px) | 0.32 | 0.41 | 0.23 | 5.58 | 10.93 | 12.86 |

At the smaller window the elevated stroke still benefited (17.31 → 13.57 px). A one-step forecast can miss a later divergence. Before increasing its depth, trace the candidate directions and projected motion over those last 18 px in both windows. A deeper search would add work to a solver already over budget.

### Cases outside limits in either prototype

Each pair gives peak / endpoint slip in CSS pixels. A recovered case meets the predeclared limits against the current grip.

| Window | Case | Current | Constrained | Next-step check | Outcome |
| ---: | --- | ---: | ---: | ---: | --- |
| 1101 | Breast and axilla · home · Follow | 4.51 / 4.51 | 8.57 / 3.46 | 0.93 / 0.93 | Recovered |
| 1101 | Breast and axilla · offset · Follow | 3.09 / 2.49 | 4.52 / 4.52 | 3.15 / 3.15 | Recovered |
| 1440 | Breast and axilla · side · Follow | 12.62 / 0.12 | 15.76 / 1.21 | 12.55 / 0.12 | Recovered |
| 1440 | Breast and axilla · high · Follow | 5.33 / 5.33 | 12.86 / 12.86 | 12.86 / 12.86 | Still fails |
| 1440 | First trimester · high · Follow | 5.85 / 0.54 | 16.90 / 0.10 | 5.85 / 0.11 | Recovered |
| 1440 | Abdomen · side · Follow | 3.95 / 0.23 | 26.97 / 26.97 | 3.97 / 0.23 | Recovered |

### By region and mode

Each cell gives p90 peak slip (CSS px) / p95 forward step time (ms). Counts pool the two window sizes.

| Region | Mode | Cases | Current | Constrained | Next-step check |
| --- | --- | ---: | ---: | ---: | ---: |
| All | Follow skin | 166 | 12.62 / 6.80 | 14.18 / 7.40 | 12.55 / 15.00 |
| All | Fixed in space | 166 | 29.04 / 8.10 | 29.04 / 8.70 | 29.04 / 8.70 |
| Early pregnancy | Follow skin | 16 | 2.43 / 3.20 | 2.43 / 3.70 | 2.43 / 4.70 |
| Early pregnancy | Fixed in space | 16 | 32.69 / 8.90 | 32.69 / 9.60 | 32.69 / 9.50 |
| First trimester | Follow skin | 16 | 2.54 / 2.90 | 2.55 / 3.70 | 2.54 / 4.30 |
| First trimester | Fixed in space | 16 | 30.05 / 8.80 | 30.06 / 8.80 | 30.06 / 8.90 |
| 20 weeks | Follow skin | 16 | 32.10 / 2.90 | 32.10 / 4.00 | 32.10 / 4.00 |
| 20 weeks | Fixed in space | 16 | 32.51 / 3.40 | 32.45 / 4.70 | 32.45 / 3.80 |
| Late pregnancy | Follow skin | 16 | 33.60 / 3.60 | 33.60 / 3.70 | 33.60 / 3.70 |
| Late pregnancy | Fixed in space | 16 | 34.88 / 3.80 | 34.88 / 4.50 | 34.88 / 4.50 |
| Abdomen | Follow skin | 16 | 15.92 / 8.90 | 16.39 / 9.80 | 16.11 / 14.90 |
| Abdomen | Fixed in space | 16 | 29.64 / 10.90 | 29.64 / 11.40 | 29.64 / 11.50 |
| Heart | Follow skin | 16 | 34.20 / 19.10 | 34.20 / 22.60 | 34.20 / 35.70 |
| Heart | Fixed in space | 16 | 32.58 / 9.00 | 32.59 / 10.60 | 32.59 / 10.70 |
| Breast and axilla | Follow skin | 32 | 12.62 / 2.30 | 12.86 / 3.20 | 12.86 / 8.60 |
| Breast and axilla | Fixed in space | 32 | 28.99 / 8.10 | 28.99 / 8.40 | 28.99 / 8.40 |
| Carotid | Follow skin | 22 | 12.01 / 5.60 | 12.42 / 10.80 | 12.01 / 20.20 |
| Carotid | Fixed in space | 22 | 10.91 / 3.80 | 10.76 / 5.70 | 10.76 / 5.70 |
| Thyroid | Follow skin | 16 | 3.01 / 5.50 | 3.01 / 6.50 | 3.01 / 16.70 |
| Thyroid | Fixed in space | 16 | 6.03 / 18.10 | 6.03 / 21.70 | 6.03 / 21.50 |

## Protocol before replay

Run the unchanged [comparison gates](README.md#decision-rules-set-before-running) against the current grip. Interleave current, [original constrained](CONTACT.md) and guarded arms in three cyclic orders per case. Keep all 332 cases and report all six prior regressions, new failures, overall cost and per-mode distributions. The earlier arm is a diagnostic control. Adoption requires passing every gate against the current grip.

Only Follow skin changes. Before committing a locally winning correction, forecast one more equal pointer increment from the original and corrected candidates using their own contact, normal, axes and grip projection. Assume unchanged direction, including at corners and releases. Read no future events. Search with the original constrained solver for each forecast, with recursion disabled. Keep the correction only if its forecast moves, stays within the jump and reversal limits, and has no more cursor error than the uncorrected forecast. Count the cost of both trials. Fixed in space must reproduce the original constrained arm.

## Replay and evidence

Use the [private build and runner](README.md#reproduce) with `--tracking` on the runner. Open the generated `report.html` for all three trajectories and the six linked cases. The [builder](build.mjs) isolates each forecast from real drag history. The [guard](constrained.mjs) checks projected motion and gap. The [summary](summarize.mjs) rejects a change in the fixed-mode control. Each window contributes 166 cases across nine regions. There were 28 partial starts and 72 off-center grips.

The benchmark ran locally at `7f9a4481`. This review branch reproduces the tested benchmark sources without unrelated documentation changes. The [earlier run](CONTACT.md#run-identity) identifies the same study, renderer and stage/grip digest. All 332 starts and both controls matched the prior log on all non-timing observations. The stability check excluded the newly added forecast counters. Three cyclic orders yielded 2,988 replays and 10,836 forward timings per arm. Chrome for Testing 148.0.7778.96 with Metal, Node 24.21.0.

- Selector SHA-256 `3bd4b5e51433d0a336b56265a39098a87c2cdf66e3f4c2585efc740c96d09176`. The private `inputs.json` pins the harness and scoring code.
- Local log 3,332,717 bytes, SHA-256 `cfef9e277dfc912715bd15bbe147d49d45f2933979e4712bf412eff3dbde4e90`. Replay timings and log digests will vary.
