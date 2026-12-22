---
description: Find open med-assets work and the decisions that govern it.
scope: backlog
status: stable
last_update: 2026-12-22
document_class: coordination
---

# Backlog

Use the [work items](items/) for status, dependencies and acceptance. New items follow the [repo-kit format](https://github.com/qianyizhang/repo-kit/blob/main/template/docs/rules/doc.md#work-item-records). Follow the [campaign workflow](../../docs/WORKFLOW.md#contribution-and-delivery) when closing a slice.

## Ready

[RGC-010 · Retire superseded compatibility paths](items/RGC-010-retire-compatibility-paths.md) covers Gallery comparisons, bronchial Stage presets, Workbench review frames and Worked playback verification.

The [six form investigations](../campaigns/teaching-exemption-recheck.md#approved-queue) cover FDI31 root seating, lymph node clefts, the nasal cast margin, the distal glans rim, parathyroid form and the UFF open channel. Check the [current scorecard](../campaigns/teaching-asset-review/current-coverage.md) before selecting an export.

```sh
rg -n '^work_status: (ready|wip|blocked)$' records/work-items/items
```

## Pending backup decision

The [Wave 2 preflight](../campaigns/asset-reconciliation-wave-2.md#slice-2d--consolidated-recovery-preparation) predates later retirements. Prepare and review a fresh plan against the [current stage](../../transport/backup-stage.json) before seeking upload approval. Keep staged copies local until verified recovery.

## Deferred

[AG-ATL-001 · Re-home imported atlases](items/AG-ATL-001-rehome-imported-atlases.md) retains the acceptance criteria for moving identity-bearing packages.

## Completed work

| Question | Decision and evidence |
| --- | --- |
| Which Gallery journeys, bookmarks and downloads survived migration? | [Gallery closeout](../campaigns/anatomy-gallery-consolidation.md#delivery-decisions) and [collection ledger](items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) |
| Which teaching tasks and models share a source? | [Lesson and model overlap](../campaigns/organ-and-lesson-overlaps.md), [asset reconciliation](../campaigns/asset-reconciliation-wave-2.md) and [teaching review](../campaigns/teaching-asset-review.md#outcome--2026-11-22) |
| What changed in tooling, storage and recovery? | [AssetKit](../campaigns/asset-toolkit.md), [compaction results](../campaigns/repository-compaction.md#local-slice-results) and [body placement](items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) |
