# Can the wider-pocket comparison reach Guides?

**The two-wave build did not meet the loader conditions.** [#02](teaching.md#02--wider-pocket) still needs the curved lower boundary. Repeating native labels did not recover it. A case-specific majority vote over 7 × 7 × 7 fine samples erased all 88 wall centers within the tested support. The 1.6 mm beam alone retained the bright interruption. The comparison protected 275 normal positions and retested 25 abnormal positions. See the [campaign results](results.md#teaching-decisions).

The two-wave build left the loader and format unchanged. #08 stays outside this experiment. See [newer evidence on the existing patch path](../ultrasound-guides-calibration/results.md#delivery) and [current entry conditions](../ultrasound-guides-calibration/rendering.md#p3-loader--conditional-variant-delivery) before reopening.

## Why the earlier demonstration is insufficient

The archived Scanner study put each affected variant in its own region as the **base** case. In the full study, the [current schema](../../../packages/contracts/schemas/ultrasound-review-v1.json) allows regional details and rejects `details` on a `VolumetricVariant`. The [asset loader](../../../packages/ultrasound-runtime/regional/volumetric-assets.ts) selects an empty list for variants. The [delivery packer](../../../sites/workbench/delivery/__main__.py) includes regional fields and the variant volume delta, with no variant detail member. A successful short-study replay proves only that isolated path.

| Task | Isolated field | Decoded field size¹ | Must stay separate |
| --- | --- | ---: | --- |
| #02 · Wider pocket | `study-v02-fine`, 189 × 112 × 182 | 15,410,304 bytes | The normal first-trimester subject, including #01 and the original cord and arm. |
| #08 · Rejected control only | `study-v08-fine`, 133 × 126 × 133 | 8,915,256 bytes | Normal mid-pregnancy thigh, chest and pelvis details, both valve states and the normal cord. |

¹ Product of grid dimensions and four bytes per decoded cell. Measure actual pack, transient, retained and GPU costs during execution. Neither the compressed file size nor this calculation establishes a runtime pass.

## Isolate what the field contributes

The [first trial](phase-1a.md) compared the issued field, repeated labels and fresh samples with 6.4 and 1.6 mm elevation at 4 MHz. Preserve those controls and the matched full field, display, seed, subject, material properties and learner task. The 1.6 mm beam with freshly sampled detail is the visual target. Reproduce the original and the removal failure on the same pose before attributing any delivery gain.

**Early feasibility check.** Can the current player reproduce the curved pocket with a case-specific volume on the original grid? The [reader](../../../sites/workbench/volumetric.py) expects the variant volume to have the regional cell count. The [comparison gate](../../../experiments/ultrasound-sweep/volumetric/relationship_gate.py) rejects changes to the preset’s region, variant or patch. Keep that identity intact. Record which spatial information the issued lattice can preserve. A renamed base study or altered case list cannot pass. Do not modify the loader in this check.

## When to consider the loader

The [current protocol](../ultrasound-guides-calibration/rendering.md#p3-loader--conditional-variant-delivery) owns this decision. It permits private work before the final #06 ruling when all other prerequisites pass. A ruling is still required for release. Preserve the current full-study controls and freeze a fresh [trial record](../../../docs/ultrasound/experiment-template.md) with the candidate case, field, placement, tissue mapping, player checks and rollback.

If the existing representation suffices, use it. Otherwise preserve the exact hold whenever a prerequisite is missing. Never inherit normal details through a variant. Keep the #01 base-case experiment independent.

## Loader comparison

| Arm | Only intended difference | Required observation |
| --- | --- | --- |
| A · Issued | Current player with the original field set | Reproduce the original opening and a second control at the locked trial pose. Use this second control for B and D. |
| B · Compatibility | Private player, same original study, no variant detail requested | No change at either matched pose in grayscale, map, support, selected case or existing detail use. |
| C · Positive control | Identical variant subject and detail in the earlier isolated arrangement | Recover the matched diagnostic witness on both modalities. Record any differences needed for the projection. |
| D · Actual variant | Use the explicit detail for that variant in the full private study | Reproduce the isolated result at matched poses with no effect on any other case. |
| A · Return | Remove the trial, reload the original player and study | Recover original ordered outputs, including after interrupted case switches. |

B versus A at the locked pose detects player drift. D versus B at that same pose tests the added field. D versus C checks the delivery path. These arms do not by themselves test whether the improved scan is readable.

### Compatibility checks

At planning time both original variant records validated and both rejected an added `details` key under the current contract. Use that exact negative control again. The full private path is required if this experiment is triggered.

- Keep the original format and public selection untouched. Test the full path in an isolated private format with explicit variant-local field identities. Reject implicit inheritance of normal detail. Apply the same field validation to both readers. Check the [contract fixtures and generated bindings](../../../packages/contracts/README.md), Python regional reader, [learner projection](../../../sites/workbench/delivery/candidate.py), pack membership and loader. Require unique names, valid dimensions, transforms, tissue IDs and digests. Check invalid, absent, substituted and wrongly scoped payloads.
- Test cold opening, normal → variant → normal, variant → normal → variant, rapid switches, a failed fetch and disposal. Exercise the saved cut, both neighbors, held-out poses and complete affected sweeps. Verify that detail is requested, decoded, assigned and released only for the named case. Keep Scanner's [inspection colors](../../../sites/workbench/guides/scanner/main.ts) consistent with the active tissues.
- Verify the actual material field on the same grid as the overlay. Protect every unaffected hash and both filling states. Inspect GPU texture limits, decoded bytes, startup, warm-frame p95 and retained memory. Compare with the same build, machine and ordered workload.
- The [relationship comparison](../../../experiments/ultrasound-sweep/volumetric/relationship_gate.py) expects the registered schema, renderer and fidelity. Keep that check intact. A changed input contract needs a private compatibility proof that enumerates the same cases, reads the mounted fields and reproduces the entire issued baseline before evaluating a trial. A hidden field, forged identity or ignored incompatibility cannot clear the gate.

## Decision

A delivery pass requires unchanged controls, a complete compatible comparison, verified recovery and a successful original learner task on both Guides and Scanner. Record each case separately and reopen only on new evidence. Reject case leakage, unsupported input, lost opening or altered controls. If a condition cannot be tested, preserve the isolated evidence and name the blocker. Neither a successful prototype nor a loader failure changes the public study.
