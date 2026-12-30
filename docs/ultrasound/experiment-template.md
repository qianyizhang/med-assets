# Regional ultrasound trial · <preset and learner action>

Copy to private scratch before the first attempt. Choose one tier using the [comparison procedure](protocol-benchmark.md#run-a-controlled-comparison), then complete **Result and handoff** for either tier. Link shared evidence by digest. Replace prompts with evidence or an explicit gap. Preserve the frozen plan when recording results.

## Compact · display only

| Freeze before tuning | Append after the trial |
| --- | --- |
| Owner, date, revision, route, preset, control capture, reference scope and holds | Identical full-field pixels, pose, seed, depth, phase, receiver and tissue inputs, or escalate to full |
| Original retest, plausible error, crop hypothesis, old and proposed windows in mm, teaching size | Matched before/after and map on the saved cut, both neighbors and reserved cuts. Check every margin and legibility |
| Protected cases, matched off-grid offsets and units, independent readers, attempt limit and rejection rule | Failures, unaffected cases and return-to-control hash |
| Surrounding landmarks needed for orientation and the parts at risk of clipping | Full field → learner crop → same landmark in context, including any lost cue |

Apply the [early screen](protocol-benchmark.md#screen-before-expanding) to the opening and protected margins before expanding a crop comparison.

## Full · acquisition, anatomy, rendering or teaching

### Decision to make

- **Owner, reviewer, date and revision** · …
- **Question** · Freeze the exact neutral prompt. Which structures should the learner locate or trace in grayscale? Name the competing structure and the cut where it enters in the private answer key.
- **Hypothesis** · If we change … then … because … . A contrary result would be …
- **Rival explanation and distinguishing test** · …
- **[Smallest credible change](refinement-spec.md#regional-scan-changes)** · Which users, cases and shared inputs can it affect? Which observation rules out a smaller change? What result justifies going deeper, and what additional checks would that require?
- **Reference** · Independent selector, source, rights, plane, side, supported cue, exclusions, rubric version and holds. Identify any illustration separately.
- **Source or field work** · Registered source sections, components, sampled cells, dependency list, protected uses and feasible retests. Record any [deferred reconstruction](refinement-spec.md#regional-scan-changes).
- **Relationship repairs** · When applicable, freeze [relationship and case IDs](../../records/campaigns/ultrasound-relationship-repairs.md), affected acquisitions, intended changes, protected sites, controls and open siblings. Record source volume, sampled cells, components, location and exposure. Define the target and rejection conditions before the first attempt.
- **Review boundary** · What can be tried now? Who must review which views before further engineering? Define a plausible-looking failure of shape, contents or orientation even if the target can be named.

### Frozen comparison

- **Identity** · Case, preset, guide route, frame, phase, mesh and volume pins, manifest, renderer, catalog, replay command and environment.
- **Regeneration for model work** · [Unmodified regional field](refinement-spec.md#regional-scan-changes), actual composer revision, fitted inputs, grid, seed, expected and rebuilt digests, patches, details and scan/map agreement. Identify any cases still unproven.
- **Images** · Full field and displayed window, viewport, saved capture hash, displayed grayscale hash, map hash and reason for any difference.
- **Fixed settings** · Contact and seating, axes, probe, patch, depth, phase, seed, receiver and display.
- **Retest coverage** · Include every consuming state. For a tracked landmark, record the actual opening index, maximum step, marker direction, informative cuts and a short sequence that skips a clue. For geometry, distinguish solid overlap, open surface contact, independent masks and final label connectivity.
- **Decision rule** · Original retest, decisive property, reference, tolerance and what failure blocks. List diagnostic measurements separately.
- **[Early screen](protocol-benchmark.md#screen-before-expanding)** · Which fixed constraints, openings, protected views and vulnerable phases could veto this arm? Name each landmark, the failure that stops it and any permitted rematch. Keep the operator’s screen separate from masked and owner review.
- **[Thin or shared tissue](protocol-benchmark.md#separate-tissue-appearance-from-identity)** · When relevant, freeze the point or trace rule, rival, distance measure and matched omission control. Which different conclusions would change the next step?
- **Controls** · Known visible example, convincing failure, unaffected stops, independent cuts or poses withheld from tuning.
- **Neighboring cuts** · [Check the physical planes](protocol-benchmark.md#verify-neighboring-planes) in each orientation after seating. Record matched offsets and units, distinct sections, aperture and prior exposure. Verify the angle and same-case target for any companion plane. Identify any repeated in-plane samples.
- **Moving boundaries** · Keep original poses and rematch signed entry and exit distances on each fitted surface. Record sampling pitch and extent. Keep shallow hits separate from true misses and challenge both without labels.
- **Bound** · Maximum attempts, stop conditions and rollback check.

| Condition | Only intended difference | Expected visible result | Evidence and measured result |
| --- | --- | --- | --- |
| A · Current | None | Reproduce the recorded limitation | Pending |
| B · Trial | … | … | Pending |
| A · Return | Restore original inputs | Recover control | Pending |

For interacting factors add C (second change alone) and D (both). Record confounds. Append one row per failed or repeated attempt.

## Result and handoff

Keep one row per explanation or material decision. Link the receipts for individual settings, rejected attempts and adverse images. Avoid copying the same results into every control.

**First decision** · Record the tested inputs, observations and verdict for each protected view. Advance, hold or reject the arm. For a stop, attach the decisive failure, rollback and reopening condition. Mark unrun checks and why they were skipped. A separate diagnostic needs its own question, bound and consequence. Complete the applicable checks below for every proposed repair.

| Observation | Choice and alternative | Effect on other uses | Evidence and next decision |
| --- | --- | --- | --- |
| … | … | … | … |

- **[Whole-path replay](protocol-benchmark.md#verify-neighboring-planes)** · For a sweep, give the planned and mounted pose, seating, scan and map at each station, including the ends. Identify the fitted mesh used for the witness and keep its source history. Record positive-area, center, side-only and interrupted positions separately from reader success.
- **Opening and return** · Check the actual first full field against the active probe geometry, then focus, switch layers, restore and verify the original extent. Compare warm and cold case changes when asset loading differs. A successful retry does not erase a first-load failure.

- **Witnesses** · Matched scan, map, adjacent cuts, sweep or phases, protected checks and one counterexample. Record counts with units and denominators. Link the [Scanner replay proof](protocol-benchmark.md#replay-an-isolated-trial) for an isolated study.
- **Relationship results** · Link the [private comparison](../../experiments/ultrasound-sweep/volumetric/README.md#compare-a-private-repair) and evidence. Record each eligible case, regression, review, hold and remaining parent separately. Keep the teaching retest independent.
- **Independent reading** · Separate original and challenge sections, repeat prompts and dissent. Lock grayscale observations before checking registered part identities, particularly when two parts share one material.
- **[Visual review](protocol-benchmark.md#review-form-and-orientation)** · Record form and contents, orientation from full field through crop and back, adjacent or orthogonal counterexample, and what remains uncertain. List each requested view, including failed or unchanged originals.
- **Owner checkpoint** · Pending, continue, revise or stop per view. Record reviewer, date, evidence and scope permitted next. Keep this separate from reader marks, technical feasibility and release readiness.
- **Visibility** · Original retest result and issue disposition. Record severity separately. For a teaching change, what demonstrates avoidance of the specific error? Record any remaining limitation and net count impact.
- **Decision** · Hold, reject, or propose for review. State what changed the decision, what remains unknown and the reopening condition.
- **Separate records** · Link the private [scoped rating](protocol-benchmark.md#rate-a-new-capture), asset checks if applicable, tested bytes and rollback. Include a promotion PR only if authorized. Keep one reusable lesson.
