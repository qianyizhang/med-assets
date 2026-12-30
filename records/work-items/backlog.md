---
description: Find open med-assets work and the decisions that govern it.
scope: backlog
status: stable
last_update: 2026-12-29
document_class: coordination
---

# Backlog

Use the [work items](items/) for status, dependencies and acceptance. New items follow the [repo-kit format](https://github.com/qianyizhang/repo-kit/blob/main/template/docs/rules/doc.md#work-item-records). Keep the existing `TAQ-*` and `US-GUIDES-001` IDs and paths for review links even though the shared checker expects an `AB-` prefix. Follow the [campaign workflow](../../docs/WORKFLOW.md#contribution-and-delivery) when closing a slice.

## Active work

No active work items as of 2026-12-28. This query lists any that have since become active.

```sh
rg -n '^work_status: (ready|wip|blocked)$' records/work-items/items
```

## Ultrasound campaign

[Ultrasound Guides v1.1](../campaigns/ultrasound-guides-v1-1.md#current-handoff) · The four private comparisons are complete. Review [#13 on the issued renal case](../campaigns/ultrasound-guides-v1-1.md#first-delivery-decision) first. Leave [G4 and #16](../campaigns/ultrasound-heart-rebuild/results.md#reopening-conditions) held for new evidence. [Release](../../docs/ultrasound/README.md#known-issues-and-the-v11-target) remains blocked.

## Deferred research

[TAQ-020 through TAQ-025](../campaigns/teaching-exemption-recheck.md#remaining-form-exceptions) retain their [form exceptions](../campaigns/teaching-asset-review/current-coverage.md). All six teaching tasks passed. Reopen an individual investigation when its stated teaching need or source evidence warrants another comparison.

## Completed work

| Question | Decision and evidence |
| --- | --- |
| Did the contact-constrained solver improve probe dragging? | [US-GUIDES-001](items/US-GUIDES-001-contact-constrained-probe.md) · [Original comparison](../../sites/workbench/tests/grip-study/CONTACT.md) · [Next-step check recovered five of six regressions but missed the runtime budget](../../sites/workbench/tests/grip-study/TRACKING.md). Keep the current grip. |
| Which compatibility paths were retired? | [Gallery links, Workbench frames and Worked verification](../campaigns/repository-compaction.md#compatibility-retirement--2026-12-24) |
| Should imported atlases move? | [Keep the original paths](../campaigns/repository-compaction.md#compatibility-retirement--2026-12-24) |
| Which Gallery journeys, bookmarks and downloads survived migration? | [Gallery closeout](../campaigns/anatomy-gallery-consolidation.md#delivery-decisions) and [collection ledger](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) |
| Which teaching tasks and models share a source? | [Lesson and model overlap](../campaigns/organ-and-lesson-overlaps.md), [asset reconciliation](../campaigns/asset-reconciliation-wave-2.md) and [teaching review](../campaigns/teaching-asset-review.md#outcome--2026-11-22) |
| What changed in tooling, storage and recovery? | [AssetKit](../campaigns/asset-toolkit.md), [compaction results](../campaigns/repository-compaction.md#local-slice-results) and [body placement](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) |

## Closed decisions

Open an ID for the original acceptance record at `929a0796`. The [current scorecard](../campaigns/teaching-asset-review/current-coverage.md) governs later teaching decisions.

| Record | Outcome |
| --- | --- |
| [AG-ATL-001](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-ATL-001-rehome-imported-atlases.md) | Keep imported atlas paths. Regrouping saved no payload bytes. |
| [AG-GAL-013](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md) | Reconciled Gallery coverage, assigned collection owners and documented retired and retained routes. |
| [AG-GAL-016](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-016-integrate-retained-teaching.md) | Integrated retained teaching stops and preserved their route, download and evidence contracts. |
| [AG-GAL-020](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-020-adopt-static-heart-repack.md) | Selected the static heart exterior r02 for its opaque exterior task. Keep its source and exact download. |
| [AG-GAL-022](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-022-complete-form-assessments.md) | Recorded task-specific ovary and esophagus assessments with neutral-material reimports and matched views. |
| [AG-GAL-023](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-023-adopt-bronchial-distal-sampling.md) | Adopted distal sampling r14 for tracing the first bronchial fork. The review concerns that task alone. |
| [AG-GAL-025](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-025-assess-next-teaching-cohort.md) | Scored three localization tasks. Close-up form evidence remained a separate question. |
| [AG-GAL-036](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-036-gallery-packed-release.md) | Delivered Gallery v14 with immutable packs and independent restore. The frozen v10 rehearsal remains a historical rollback. |
| [RGC-007](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) | Shared abdomen and neck torsos by subject. Applied qualified HRA posture transforms per use and kept distinct contact surfaces when the shared shell failed. |
| [RGC-010](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-010-retire-compatibility-paths.md) | Retired superseded Gallery aliases and review paths. Preserved explicit frame IDs and exact chapter evidence. |
| [TAQ-010](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/TAQ-010-refine-teaching-risks.md) | Refined ten learner views. The lymph node metadata conflict and other evidence limits remain in the exact-export decisions. |
