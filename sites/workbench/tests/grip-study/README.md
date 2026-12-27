# Probe steering experiment

Compare the [Guides grip](../../guides/probe-grip.js) with two alternative surface estimates, the [contact-constrained solver](CONTACT.md) or its [one-step tracking check](TRACKING.md). This directory owns a private test build only. No variant switch ships with Guides. See the [original surface comparison](RESULTS.md#run-identity) for its baseline and replay limits.

## Decision rules set before running

Use identical starts and pointer samples within a case. Count blocked samples in all errors. The endpoint is the farthest requested point before release. Score the retraced return and the released pose separately. Each unique case gets one vote. Use three cyclically interleaved repeats for cost and determinism. Keep the baseline unless a challenger clears every gate.

- **Contact.** No loss from the initial center-line fraction. Keep registered skin hits, volume bounds, seating from 0 through 16 mm, compression and fixed axes. A substep travels at most 1 mm tangentially with at most 3 mm of depth correction. Reject a facet below 0.65 alignment. Flag an observed move over √10 mm per substep, any nonfinite solve, and beam or width changes above 2° per input pixel plus 0.25°. Report sampled face support separately. A loss over 5 percentage points of minimum face support against the paired baseline blocks adoption.
- **Repeatability.** Require return within 1 px and pose agreement within 0.05 mm and 0.25°. Compare repeated and rebatched scans using the [normal tolerances](../guide-motion-metrics.mjs). No new wrong-way steps over 2 px or visible jumps over twice the requested step plus 2 px on the outward stroke.
- **Tracking.** Reduce the median or 90th percentile of peak slip by at least 10% and 0.5 px, with neither percentile of endpoint or peak increasing by more than 0.5 px. No paired peak or endpoint regression over 2 px. For Radial down and its ±12 px diagonals in Follow skin keep peak below 5 px and the laptop down-left endpoint below 2.6 px. Keep the named carotid checks, including the fixed silhouette stop and oblique grip.
- **Cost.** Median and p95 solver time per forward step must be within 1.25× baseline overall. Report per-region and mode distributions. Timing excludes playback preparation, validation, render and readback. Prefer the simpler qualifying model. Remove a heuristic only after a paired ablation clears the same safety and non-regression checks across the full matrix.

These are engineering thresholds for this study. The renderer defines contact and image formation. The test samples do not establish physical full-face contact or clinical validity.

## Reproduce

Use the [prepared Workbench](../../README.md#check-both-launchers), Node 24 and a fresh ignored output directory. Run from the repository root at the study revision. [Build](build.mjs) checks the SHA-256 of the stage and grip directly, so a shallow checkout works. The baseline identifier in new reports hashes the ordered pair of source paths and digests in `inputs.json`. If either source changes, return to the study revision before replaying.

```sh
study=sites/workbench/tests/grip-study
out=.artifacts/grip-study/new-run
node --test "$study/study.test.mjs"
node "$study/build.mjs" "$out"
node "$study/run.mjs" "$out"
node "$study/summarize.mjs" "$out"
```

For the two constrained variants together with the current grip, add `--tracking` to the runner. Use `--contact` for just the first prototype and the current grip. Omitting both flags runs the original surface comparison.

Open `report.html` in the output directory. Keep the JSONL and CSV files local. The runner uses a disposable browser on loopback and closes it and its server on exit. Use `--smoke` on the runner to check the laptop diagonal and a steep grip before a full run. Reuse of an existing run log is rejected.

## What changes in the surface comparison

- [A](surface.mjs) fits a spatially smoothed height surface with a circular Gaussian kernel, σ = 3 mm. Three rings sample the same patient-scale neighborhood for every lens.
- [B](surface.mjs) fits a local height surface with an anisotropic Gaussian truncated at the lens perimeter. Its axes follow the projected width and elevation of the held probe. Half-width is half the linear field or half the chord of a curved lens. Elevation spans 5.28 or 12.2 mm from the [displayed lens](../../../../packages/ultrasound-runtime/volumetric/scene-3d.js). Both fits use a center sample and up to 24 nearby rays. Missing and poorly aligned hits do not contribute. A rank-deficient fit stops the trial.
- The fitted slopes determine the steering tangent and the normal used to transport the probe. The fitted heights never replace a contact. A and B replace the four-neighbor surface estimate and its incomplete-patch correction. All arms retain the original mesh, bounded substeps, fold rejection, turn limits, camera projection, seating, compression and scan engine.
- The same separation would let tilt and rock change orientation about a fixed contact, rotate turn the width about the beam, and compression vary load along the beam. Each proposed pose must be reseated and checked against the actual contact map. This study varies the starting angles and holds the load fixed. It tests direct slides only.

## What was measured

The [runner](run.mjs) orbits and selects actual geometry through Guides. A private Vite transform compiles the pinned slide and event-accumulation code inside the stage with isolated input state. The [replay](replay.mjs) freezes the same physical pick, pose, viewport, camera and pointer offsets for all arms. It runs the solver synchronously, audits accepted states outside the timer and sends the release pose through the live scan renderer. This measures solver time, not input-to-display latency.

The matrix covers nine openings, two sizes, both orientation modes, five orbits, direct and near-edge picks, two sets of manual angles, straight paths, corners and retraced returns. Extra breast paths include 12 px left or right and 36 px down, and the 15 px right offset. The carotid cases include Transverse and Internal. A steep pose can still be fully supported. Count partial starts from the actual aperture.

Three cyclic orders balance first and last positions for the surface comparison. The [two-arm study](CONTACT.md#protocol-before-replay) alternates order. Middle repeats coalesce outward events per straight segment for the separate release comparison. The renderer draws each release. Compare RGBA and both pose axes within a model, since different models can legitimately reach different poses. The [summary](statistics.mjs) uses the worst repetition per case for errors and pools all timed forward solves for cost. The central imaging line and the sampled face are different measurements. The latter uses in-lens elevation rows and interpolated lens edges of the registered contact map. It cannot guarantee continuous physical contact.

Targeted removals disable the history, the linear edge turn or the extra ¾ and ½ trial steps individually. These runs replay the trajectory once per case without scan readback. They can rule out removal but cannot certify it.
