---
description: Find open med-assets work and the decisions that govern it.
scope: backlog
status: stable
last_update: 2026-12-30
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

[Ultrasound Guides v1.0.1](../../docs/ultrasound/release-v1.0.1.md) retains 12 visibility issues. Keep [#16 and G4](../campaigns/ultrasound-heart-rebuild/results.md#reopening-conditions) separate from the remaining work. G5 needs independent registration. [v1.1](../../docs/ultrasound/README.md#known-issues-and-the-v11-target) remains held.

## Deferred research

[TAQ-020 through TAQ-025](../campaigns/teaching-exemption-recheck.md#remaining-form-exceptions) retain their [form exceptions](../campaigns/teaching-asset-review/current-coverage.md). All six teaching tasks passed. Reopen an individual investigation when its stated teaching need or source evidence warrants another comparison.

## Completed work

Use the [rebuild owners](../campaigns/maintained-state/recipe-dependencies.md) for current replay. The [maintained-state audit](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/maintained-state/audit.md) and [seven acceptance checks](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/maintained-state/README.md) describe the November baseline. Use those checkouts for historical counts and recovery receipts.

| Question | Decision and evidence |
| --- | --- |
| Did the contact-constrained solver improve probe dragging? | [US-GUIDES-001](items/US-GUIDES-001-contact-constrained-probe.md#decision-and-replay) · Keep the current grip. The last prototype missed the tracking and runtime targets. |
| Which compatibility paths were retired? | [Gallery links, Workbench frames and Worked verification](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/repository-compaction.md#compatibility-retirement--2026-12-24) |
| Should imported atlases move? | [Keep the original paths](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/repository-compaction.md#compatibility-retirement--2026-12-24) |
| Which Gallery journeys, bookmarks and downloads survived migration? | [Gallery closeout](../campaigns/anatomy-gallery-consolidation.md#delivery-decisions) and [collection ledger](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) |
| Which teaching tasks and models share a source? | [Lesson and model overlap](../campaigns/organ-and-lesson-overlaps.md), [asset reconciliation](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/asset-reconciliation-wave-2.md) and [teaching review](../campaigns/teaching-asset-review.md#outcome--2026-11-22) |
| What changed in tooling, storage and recovery? | [AssetKit](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/asset-toolkit.md), [compaction results](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/repository-compaction.md#local-slice-results) and [body placement](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) |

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
