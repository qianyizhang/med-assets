# Interaction surface decision

**Keep the current grip. Both experimental fits regress the breast diagonal even when they preserve all 81 imaging-line samples.** Neither qualifies as a replacement under the [predeclared rules](README.md#decision-rules-set-before-running). The experimental build is separate from Guides.

| Follow skin · endpoint gap in CSS px | Current | A · Spatial smoothing | B · Footprint fit |
| --- | ---: | ---: | ---: |
| Laptop Radial, 12 left and 36 down | 2.32 | 7.10 | 13.14 |
| Laptop Radial, 12 right and 36 down | 2.97 | 11.68 | 12.76 |
| Laptop Radial, 15 right and 36 down | 2.49 | 1.59 | 0.80 |
| Desktop Radial, 36 down | 0.41 | 3.21 | 3.52 |
| Desktop carotid Internal, 36 right | 4.83 | 4.98 | 0.13 |

The baseline already resolved the original 13.84 px laptop down-left regression. A fresh player replay measured 2.32 px at the turn, a 2.32 px outward peak, 2.71 px including the return, under 0.01 px residual after retracing and 0.98 px on release. All five event counts gave identical final scan pixels on that path. The separate 15 px right stroke still has a 2.49 px endpoint. B helps that stroke but loses more than 10 px on the opposite diagonal.

A fixed smoothing radius and a lens-scaled plane each replace the local tangent estimate and its incomplete-patch recovery. Neither replacement justifies deleting the current recovery. Keep the short step candidates, the linear edge adjustment and the retrace history. The paired removals below expose a failure for each. No evidence here permits removing pressure, seating, angle, contact or fold guards. Keep the simpler current estimator and investigate projection conditioning at the worst silhouettes before expanding the solver.

## Limits and interpretation

The [solver comparison](README.md) covered 332 paired cases. Both alternatives lowered median peak error, but by less than the required 0.5 px. Both worsened the 90th percentile and took longer per step. A missed six named checks, B nine. Both cleared the relative runtime limit. Neither improved enough to justify a new surface estimator.

- All three held the starting line support in every tested case, including 28 partially supported starts. Seating stayed within 16 mm and fixed axes and compression were unchanged. Across the three arms the largest observed substep was 2.37 mm or less. No abrupt turn or oversized screen jump crossed the thresholds. All models showed one 2.56–2.58 px reversal at the desktop heart's partially supported fixed-angle corner. Retain it as an unresolved case.
- No release scan or pose comparison failed. All returns were within 0.01 px. Baseline peak slip matched the earlier live-player check on all 180 common orbit cases within 0.01 px. The paired models share the same renderer. Different resulting poses need not give identical scans across models.
- Full line support did not guarantee uniform support over the sampled face. On the laptop down-left drag, the minimum sampled face support fell from 98.3% to 92.8% with A. B exceeded the five-point loss threshold on a breast edge grip and a rear thyroid view. The elevation samples are interpolated from the renderer's map. They do not measure continuous physical support.
- Timing covers 10,836 forward solver steps per model on one machine. Results describe these settings, starts and input paths. No human usability, clinical, cross-device or production rendering-latency claim follows. Re-run the benchmark before reconsidering either prototype.

## Paired results

Three cyclic orders, 2988 primary runs and 1146 single-removal runs. One case combines a region, view, path, grip location, orientation and window size. Errors in CSS pixels include blocked movement and use the worst repetition. Each case contributes once. Solver cost pools forward steps. Lower error and time are better.

| Model | Endpoint p50 / p90 | Release p90 | Peak p50 / p90 | Peak ≤4 px | Limited | Step ms p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| base | 0.12 / 25.78 | 25.78 | 1.18 / 25.78 | 232 | 72 | 2.70 / 7.80 |
| A | 0.10 / 27.09 | 27.09 | 0.82 / 27.09 | 227 | 76 | 3.00 / 8.30 |
| B | 0.11 / 27.10 | 27.10 | 0.85 / 27.10 | 228 | 73 | 3.00 / 8.20 |

| Model | Peak better / worse by >2 px | Endpoint better / worse by >2 px | Min. line | Median of min. sampled face | Face regressions >5 pp | Return failures | Scan or pose failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| base | 0 / 0 | 0 / 0 | 65.4% | 99.3% | 0 | 0 | 0 |
| A | 9 / 17 | 8 / 16 | 65.4% | 99.3% | 1 | 0 | 0 |
| B | 16 / 19 | 12 / 16 | 65.4% | 99.0% | 2 | 0 | 0 |

## Region and orientation

Each cell shows **endpoint p90 / peak p90 · median step ms / p95 ms** across both window sizes. Endpoint means the turn before release. Peak covers the entire out-and-back stroke.

| Region | Mode | Cases | Current | A | B |
| --- | --- | ---: | ---: | ---: | ---: |
| Early pregnancy | Follow | 16 | 1.28 / 2.43 · 2.50 / 3.10 | 1.11 / 2.43 · 2.70 / 3.20 | 2.03 / 2.44 · 2.70 / 3.30 |
| Early pregnancy | Fixed | 16 | 32.69 / 32.69 · 2.50 / 8.80 | 32.69 / 32.69 · 2.70 / 9.20 | 32.70 / 32.70 · 2.70 / 9.20 |
| First trimester | Follow | 16 | 0.54 / 2.54 · 2.50 / 2.90 | 0.53 / 2.49 · 2.70 / 3.10 | 0.44 / 2.04 · 2.70 / 3.00 |
| First trimester | Fixed | 16 | 30.05 / 30.05 · 2.40 / 8.90 | 30.05 / 30.05 · 2.60 / 9.30 | 30.05 / 30.05 · 2.60 / 9.20 |
| 20 weeks | Follow | 16 | 32.10 / 32.10 · 2.40 / 2.80 | 32.15 / 32.15 · 2.70 / 3.20 | 32.16 / 32.16 · 2.70 / 3.30 |
| 20 weeks | Fixed | 16 | 32.51 / 32.51 · 2.40 / 3.60 | 32.51 / 32.51 · 2.60 / 4.10 | 32.51 / 32.51 · 2.60 / 4.30 |
| Late pregnancy | Follow | 16 | 33.60 / 33.60 · 2.80 / 3.60 | 33.62 / 33.62 · 3.00 / 4.10 | 33.86 / 33.86 · 3.10 / 3.90 |
| Late pregnancy | Fixed | 16 | 34.88 / 34.88 · 2.80 / 4.10 | 34.88 / 34.88 · 3.10 / 4.60 | 34.88 / 34.88 · 3.10 / 4.50 |
| Abdomen | Follow | 16 | 15.92 / 15.92 · 3.10 / 9.00 | 16.23 / 16.23 · 3.40 / 9.10 | 16.31 / 16.31 · 3.40 / 4.70 |
| Abdomen | Fixed | 16 | 29.64 / 29.64 · 3.40 / 11.00 | 29.64 / 29.64 · 3.70 / 11.90 | 29.64 / 29.64 · 3.90 / 11.80 |
| Heart | Follow | 16 | 34.20 / 34.20 · 6.20 / 19.40 | 34.03 / 34.03 · 6.70 / 20.00 | 33.92 / 33.92 · 6.40 / 18.00 |
| Heart | Fixed | 16 | 32.58 / 32.58 · 5.20 / 9.60 | 32.58 / 32.58 · 5.70 / 10.80 | 32.58 / 32.58 · 5.70 / 10.90 |
| Breast and axilla | Follow | 32 | 7.23 / 12.62 · 1.60 / 2.30 | 20.84 / 20.84 · 1.90 / 2.70 | 16.80 / 16.80 · 1.70 / 2.40 |
| Breast and axilla | Fixed | 32 | 28.99 / 28.99 · 1.90 / 8.30 | 30.50 / 30.50 · 2.10 / 8.70 | 29.01 / 29.01 · 2.20 / 9.70 |
| Carotid | Follow | 22 | 12.01 / 12.01 · 2.70 / 5.30 | 4.98 / 4.98 · 3.00 / 4.40 | 9.59 / 9.59 · 3.10 / 4.20 |
| Carotid | Fixed | 22 | 10.91 / 10.91 · 2.70 / 3.80 | 10.91 / 10.91 · 3.10 / 4.20 | 10.91 / 10.91 · 3.10 / 4.20 |
| Thyroid | Follow | 16 | 0.87 / 3.01 · 3.50 / 5.40 | 0.48 / 3.69 · 3.80 / 6.20 | 0.35 / 2.07 · 3.80 / 5.50 |
| Thyroid | Fixed | 16 | 0.10 / 6.03 · 3.40 / 18.60 | 0.10 / 6.03 · 3.80 / 19.40 | 0.10 / 5.94 · 3.80 / 14.00 |

## Removing one safeguard at a time

Each cell shows failed comparisons / attempted removals. Each test is paired with the same model. Failure includes exceeding a named limit that the full model passed. These are targeted probes without scan readback.

| Removed | Current | A | B |
| --- | ---: | ---: | ---: |
| Retrace history | 81 / 160 | 76 / 160 | 82 / 160 |
| Linear edge adjustment | 10 / 62 | 10 / 62 | 5 / 62 |
| Extra short trials | 4 / 160 | 2 / 160 | 1 / 160 |

## Run identity

The numbers above describe the original local run. The replay checkout includes the later keyboard shortcut extraction in `stage.js`. The steering code and grip are unchanged. [Build](build.mjs) pins the replay files by content and records a new baseline identifier. Keep fresh timings and entry hashes separate from the historical run.

- Baseline `654f4f3c6f0632fa2a0c37fbe456751905bd8b51`. A and B use the same [implementation](surface.mjs), SHA-256 `d4e6ae118325029eeddc5cb3b764ba2f42f4f2ca26e1bf3b179afd26b17c0de6`. The private experiment entry is `fdf56afeb22e828fce79043ad87940dcb4fd21de19e1deda96f89908a3454893`.
- Chrome for Testing 148.0.7778.96 with Metal. Study `e3269372dba428793c547c4c1f7358c51d0d65b0e516e0fc1eeaf204c374ed09`, renderer `219f8737033c242ec1c656cf69524be6b0c095675b04c8dc4fad7922d45892b8`.
- The full local JSONL measured 3969109 bytes, SHA-256 `bbcab00e59590e89616b0836121f4d4f436c52c45d74fa29eacce0851ead18de`. [Reproduce the study](README.md#reproduce) for fresh local measurements. Elapsed times and the resulting log digest are machine-specific.
