# Direct slide comparison · US-GUIDES-001

The first comparison ran locally at `eef77ab3`. Its benchmark sources are identical at `f28089af` on the review branch. See the [one-step tracking check](TRACKING.md) for the follow-up with both prototypes and the current grip.

## Decision · 2026-12-27

**Keep the current grip. Six Follow skin cases exceeded the paired limits, including two new jumps.** The median improvement of 0.325 px (27.5%) fell short of the required 0.5 px. The 90th percentile rose by 0.40 px. Neither percentile cleared the improvement gate. No player or study change is proposed.

| Across 332 cases | Current | Constrained |
| --- | ---: | ---: |
| Peak slip p50 / p90 (CSS px) | 1.18 / 25.78 | 0.86 / 26.18 |
| Endpoint p50 / p90 (CSS px) | 0.12 / 25.78 | 0.12 / 26.18 |
| Release p90 (CSS px) | 25.78 | 26.18 |
| Peak at most 4 px | 232 | 231 |
| Movement limit reached | 72 | 75 |
| Reversals / jumps | 1 / 0 | 0 / 2 |
| Forward step p50 / p95 (ms) | 2.80 / 8.20 | 2.90 / 9.60 |

Peak slip improved by more than 2 px in six cases and worsened by more than 2 px in five. A sixth regression exceeded the endpoint allowance alone. All named carotid checks passed. Both pooled cost statistics cleared the runtime gate. Individual modes can cost more, particularly Follow skin in the heart and carotid.

Both arms preserved imaging-line support, seating, compression and fixed axes, including 28 partial starts. No abrupt turn, invalid registered contact, failed return or repeat failure occurred in any region or mode. Maximum return error was under 0.01 px. Repeated release pixels matched exactly within each arm. The largest loss of minimum sampled face support against the paired control was 0.49 percentage points at the laptop breast offset. These are simulated direct slides on one machine. The measurements exclude drawing time, human usability and continuous physical coupling.

### Where tracking failed

Each row is a Follow skin failure. Positive endpoint changes mean more slip. The abdominal grip stopped near 9 px during a requested 36 px stroke while retaining full sampled support. The first-trimester grip caught up abruptly, masking the problem at the endpoint.

| Window width | Case | Peak current → constrained (px) | Endpoint change (px) | Other failure |
| ---: | --- | ---: | ---: | --- |
| 1440 | Abdomen, far side | 3.95 → 26.97 | +26.74 | |
| 1440 | First trimester, elevated | 5.85 → 16.90 | −0.44 | Jump |
| 1440 | Breast, elevated | 5.33 → 12.86 | +7.53 | |
| 1101 | Breast, straight down | 4.51 → 8.57 | −1.05 | Named 5 px limit |
| 1440 | Breast, far side | 12.62 → 15.76 | +1.09 | Jump |
| 1101 | Breast, 15 px right and 36 down | 3.09 → 4.52 | +2.03 | |

### What to investigate

A separate post hoc check repeated the same paths and starts with one term at a time removed. It covered breast home, far side, elevated, down-left and offset at both sizes plus the two worst desktop cases above. All 12 were Follow skin. Rebuild each variant independently by omitting the final refinement call or zeroing one penalty in [the selector](constrained.mjs). These comparisons explain individual failures and cannot qualify a variant.

| Peak slip (px) | Current | Prototype | Without correction | Without travel penalty | Without face penalty |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desktop abdomen, far side | 3.95 | 26.97 | 3.95 | 26.97 | 26.97 |
| Desktop first trimester, elevated | 5.85 | 16.90 | 5.85 | 16.90 | 16.90 |
| Desktop breast, elevated | 5.33 | 12.86 | 5.33 | 12.86 | 12.86 |
| Laptop breast, elevated | 17.31 | 12.25 | 17.31 | 12.25 | 12.25 |
| Laptop breast, straight down | 4.51 | 8.57 | 4.24 | 3.11 | 8.57 |
| Desktop breast, far side | 12.62 | 15.76 | 15.76 | 12.54 | 15.76 |

The extra projected correction helped one elevated breast view and hurt the other. Removing the travel penalty recovered the far-side breast path. Removing the face penalty alone left all 12 peaks unchanged to two decimals. If revisiting the solver, test whether the correction preserves motion on the next step before accepting it. Retain both elevated views as controls and repeat the entire comparison before adoption.

## Protocol before replay

Keep the default unchanged pending review. Compare the [pinned current grip](../../guides/probe-grip.js) with a contact-constrained search in the private driver. Use all [existing decision rules](README.md#decision-rules-set-before-running) unchanged, including blocked samples, the named breast and carotid checks and the 1.25× cost budget. A candidate must clear every gate. Preserve all existing safeguards. No removal tests in this comparison.

Freeze each pose, camera, grip and path once. Use both windows, both slide orientations and all 332 paired cases. Alternate first arm by case and repetition, with three repeats per arm. Coalesce the middle release. Report worst observed error per case and pool all forward solve times. Compare each release only with the matching model and start. Check the current grip against the historical diagonal before interpreting differences.

## Model

The [private build](build.mjs) injects a second candidate selector into the pinned grip. The normal player has no switch. Both arms use the same trial generator and retained drag history.

- **Patient** · The stage casts bounded steps on the registered mesh, checks volume bounds and rejects folds. The shared renderer seats each trial on that mesh.
- **Probe** · Each trial moves one rigid frame. The lens geometry determines the elevation samples. [The selector](constrained.mjs) rejects a reduction in starting aperture support, even for partial starts. It treats contact across the face separately. The renderer map samples 81 columns at interior rows and the two interpolated lens edges. This estimates coupling at sampled locations only.
- **Projection** · Project the picked housing point after each turn and seating adjustment. Score squared cursor error in CSS pixels plus squared penalties for lost face support relative to the start (1 px per five percentage points) and translation (0.1 px/mm). A candidate has to beat the squared cursor error of holding still. With more than 0.5 px remaining, try one bounded correction using the two projected tangent derivatives. Reseat and recheck the correction. The weights are engineering choices shared across regions.
- **Motion** · Fixed in space holds both probe axes. Follow skin transports them with the surface, retaining the bounded edge adjustment. The prototype only tests direct slides. Tilt and rock could pivot the frame about either contact tangent, rotation could turn width about the beam, and compression could vary the allowed load along the beam. Each would need new trial limits and a fresh seating and support check before projection.

## Replay

Use the [same setup and build](README.md#reproduce) in a fresh output directory. Pass `--contact` to the runner for this comparison.

```sh
node "$study/run.mjs" "$out" --contact
node "$study/summarize.mjs" "$out"
```

Open `report.html` for trajectories and matched cases. Use `by-region.csv` for both modes in each region, `cases.csv` for individual failures and `summary.json` for the decision and source hashes. Keep the raw log and generated reports private.

## By region and orientation

Peak slip includes blocked samples and returns, in CSS pixels. Step times are milliseconds per forward solve. The two windows contribute equally to case counts.

| Region | Orientation | Cases | Peak p50 / p90 · current | Constrained | Step p50 / p95 · current | Constrained |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| All | Follow skin | 166 | 1.31 / 12.62 | 1.15 / 14.18 | 2.70 / 7.30 | 2.80 / 9.70 |
| All | Fixed in space | 166 | 0.86 / 29.04 | 0.43 / 29.04 | 2.90 / 8.90 | 3.10 / 9.40 |
| Early pregnancy | Follow skin | 16 | 0.13 / 2.43 | 0.13 / 2.43 | 2.60 / 2.90 | 2.60 / 3.80 |
| Early pregnancy | Fixed in space | 16 | 0.13 / 32.69 | 0.13 / 32.69 | 2.60 / 9.10 | 2.70 / 9.70 |
| First trimester | Follow skin | 16 | 0.06 / 2.54 | 0.06 / 2.55 | 2.50 / 2.80 | 2.50 / 3.80 |
| First trimester | Fixed in space | 16 | 0.08 / 30.05 | 0.08 / 30.06 | 2.50 / 9.00 | 2.50 / 9.00 |
| 20 weeks | Follow skin | 16 | 0.17 / 32.10 | 0.17 / 32.10 | 2.50 / 2.80 | 2.60 / 4.00 |
| 20 weeks | Fixed in space | 16 | 0.10 / 32.51 | 0.10 / 32.45 | 2.50 / 3.60 | 2.60 / 4.10 |
| Late pregnancy | Follow skin | 16 | 0.09 / 33.60 | 0.09 / 33.60 | 2.80 / 3.60 | 3.00 / 3.70 |
| Late pregnancy | Fixed in space | 16 | 0.11 / 34.88 | 0.11 / 34.88 | 2.90 / 4.00 | 3.00 / 4.60 |
| Abdomen | Follow skin | 16 | 3.21 / 15.92 | 2.67 / 16.39 | 3.10 / 8.70 | 3.30 / 10.10 |
| Abdomen | Fixed in space | 16 | 15.10 / 29.64 | 15.10 / 29.64 | 3.40 / 11.10 | 4.40 / 11.70 |
| Heart | Follow skin | 16 | 2.10 / 34.20 | 2.09 / 34.20 | 6.90 / 20.10 | 7.20 / 31.20 |
| Heart | Fixed in space | 16 | 1.99 / 32.58 | 1.98 / 32.59 | 6.30 / 12.00 | 6.60 / 13.30 |
| Breast and axilla | Follow skin | 32 | 2.71 / 12.62 | 2.24 / 12.86 | 1.60 / 2.30 | 1.80 / 3.40 |
| Breast and axilla | Fixed in space | 32 | 12.72 / 28.99 | 12.72 / 28.99 | 2.00 / 8.40 | 2.50 / 8.60 |
| Carotid | Follow skin | 22 | 1.91 / 12.01 | 2.32 / 12.42 | 2.80 / 7.60 | 3.80 / 15.10 |
| Carotid | Fixed in space | 22 | 0.38 / 10.91 | 0.38 / 10.76 | 2.90 / 6.00 | 3.10 / 6.60 |
| Thyroid | Follow skin | 16 | 0.87 / 3.01 | 0.46 / 3.01 | 3.60 / 5.60 | 3.60 / 6.90 |
| Thyroid | Fixed in space | 16 | 0.10 / 6.03 | 0.11 / 6.03 | 3.50 / 19.60 | 3.50 / 23.90 |

## Run identity

- Local baseline `70e37c04` (same stage and grip as `5ebb90fd`), stage and grip digest `6d2849e7f0746387ef1c78dfda0aec887dc6cee805942efef5f68250e83c1b6a`. Prototype SHA-256 `bdc34e1918f3796e852a5717325dddb259b17f799bc2b96127e342d548007bf1`. Both ran in the same private build. The [builder](build.mjs) records the stage, grip, solver, replay and scoring sources in `inputs.json`.
- Node 24.21.0, Chrome for Testing 148.0.7778.96 with Metal. Study `e3269372dba428793c547c4c1f7358c51d0d65b0e516e0fc1eeaf204c374ed09`, renderer `219f8737033c242ec1c656cf69524be6b0c095675b04c8dc4fad7922d45892b8`.
- 1,992 primary replays. Each arm ran first 498 times and supplied 10,836 forward timings. All 332 initial states, baseline peak and endpoint errors and limit flags matched the [previous study](RESULTS.md#run-identity). There were 72 off-center cases. The private primary log was 2,232,056 bytes, SHA-256 `9142c77aeae2ec80262fcccfe6b1fcdc0680cc04985ba7bfdc19be0fd0d0db2c`. Timing and log digests vary across runs.
