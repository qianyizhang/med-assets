---
description: Test whether a shared footprint contact model improves probe control across regions.
scope: Ultrasound Guides
status: stable
last_update: 2026-12-30
document_class: work_record
work_id: US-GUIDES-001
work_status: done
work_kind: research
added: 2026-12-26
tags: ultrasound, interaction
depends_on: none
residual_of: none
residual_items: none
---

# US-GUIDES-001 · Compare a contact-constrained probe solver with the current grip

## Intent

Can one rigid-body solver track the picked point across camera angles and curved skin without region-specific tuning? Prototype it alongside the [current grip](../../../sites/workbench/guides/probe-grip.js). Keep the default unchanged until the comparison is reviewed.

## Acceptance Criteria

- [x] Model contact across the probe footprint. Separate patient geometry, probe geometry, camera projection and allowed motion. Start with direct slides in **Fixed in space** and **Follow skin**. Describe how tilt, rock, rotation and compression would use the same model.
- [x] Preserve the registered surface, seating and compression limits, starting aperture support and mode-specific axes. Reject surface jumps. Distinguish contact along the imaging line from support across the face.
- [x] Pin both revisions and replay identical [movement checks](../../../sites/workbench/guides/README.md#check-movement-against-the-scene) across nine regions, both window sizes and multiple orbits. Include the breast radial boundary, carotid silhouette, partial support, off-center grips and reversals.
- [x] Set decision thresholds before comparing. Report slip including blocked samples, support loss, abrupt turns, return error, scan repeatability and per-step runtime by region and mode. Repeat and interleave runs. Record regressions and recommend adoption, iteration or keeping the current solver.

## Decision and replay

Keep the [current grip](../../../sites/workbench/guides/probe-grip.js). The earlier
[surface fits](https://github.com/qianyizhang/med-assets/blob/35cb6278ddf40918ea28ea36c183d6071e795240/sites/workbench/tests/grip-study/RESULTS.md) both lost tracking on a diagonal breast slide.
Across 332 paired cases, the final one-step prototype missed one elevated breast
slide by 7.53 CSS px more than the current grip. Its median gain of 0.458 px
fell short of 0.5 px and the 90th percentile did not improve. Forward-step
p95 rose from 7.70 to 11.40 ms, exceeding the 25% allowance. Times exclude
rendering and describe one machine. Sampled face support estimates simulated coupling.

The private prototypes and their decision tests retired on 2026-12-30. For the
[protocol and replay](https://github.com/qianyizhang/med-assets/blob/35cb6278ddf40918ea28ea36c183d6071e795240/sites/workbench/tests/grip-study/README.md), use a separate checkout of
`35cb6278` with the matching private study. The comparisons below preserve
the run identities, failed cases and controls. Keep using the [Guides movement
checks](../../../sites/workbench/guides/README.md#check-movement-against-the-scene)
for the shipping player.

## Context and Trade-offs

The breast case tests a wide face spanning a ridge. The carotid case tests motion lost to projection. A valid pose may leave the grip behind the cursor. Keep contact constraints hard and minimize tracking error and unnecessary pose changes within those limits.

## Status History

| Date | Actor | From | To | Reason |
| --- | --- | --- | --- | --- |
| 2026-12-26 | Maintainer | — | ready | Selected as the next Guides experiment. |
| 2026-12-27 | Codex | ready | wip | Pinned the comparison rules and built a private prototype. |
| 2026-12-27 | Codex | wip | done | Finished the paired replay and retained the existing default for review. |

## Implementation Ledger

| Date | Event | Evidence | Consequence | Follow-up | Review |
| --- | --- | --- | --- | --- | --- |
| 2026-12-27 | finding | [332 paired cases and targeted reruns](https://github.com/qianyizhang/med-assets/blob/35cb6278ddf40918ea28ea36c183d6071e795240/sites/workbench/tests/grip-study/CONTACT.md) | Six regressions in Follow skin, including two jumps. Keep the current grip. | Review the comparison before considering any change to Guides. | pending |
| 2026-12-27 | finding | [One-step tracking check](https://github.com/qianyizhang/med-assets/blob/35cb6278ddf40918ea28ea36c183d6071e795240/sites/workbench/tests/grip-study/TRACKING.md) | Five of six regressions recovered. One slide still fails and p95 cost exceeds budget. Keep the current grip. | Review both elevated breast paths and runtime before extending the forecast. | pending |
