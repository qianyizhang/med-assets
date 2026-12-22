---
description: Discover and triage cross-session med-assets work.
scope: backlog
status: stable
last_update: 2026-12-01
document_class: coordination
---

# Backlog

Start with the [Anatomy Gallery campaign](../campaigns/anatomy-gallery-consolidation.md) for wave order and scope. Open work items carry their status, dependencies and acceptance in their [records](items/). Completed items may be recorded together with their campaign’s verified results. Gallery and atlas items keep their established `AG-GAL` and `AG-ATL` IDs. Use the record structure from the [repo-kit work-item format](https://github.com/qianyizhang/repo-kit/blob/main/template/docs/rules/doc.md#work-item-records).

| Tag | Scope |
| --- | --- |
| gallery | Product, routes and visitor journeys |
| repository | Ownership, compaction and local replay |
| evidence | Reviewed exports, views and findings |
| transport | File compatibility, delivery and recovery |

```sh
rg -n '^work_status: (ready|wip|blocked)$' records/work-items/items
```

The [collection ledger](items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) records the migrations and public cutovers. The [Gallery walkthrough](../campaigns/anatomy-gallery-consolidation.md#between-waves-2-and-3--feel-the-vibe) sets the direction for editorial rework after the moves. [Oral spaces and regional locators](items/AG-GAL-016-integrate-retained-teaching.md#oral-spaces-and-regional-locators) passed the maintainer walkthrough. The maintainer approved the three bilingual pathways, dental arch identification and small archive migrations with recoverable evidence in the same local batch.

## Teaching asset review

The [maintained-state campaign](../campaigns/maintained-state/README.md) and [asset toolkit campaign](../campaigns/asset-toolkit.md) record the implementation and its checks. Use the [asset workflow](../../docs/WORKFLOW.md#maintaining-an-asset) for current rebuild, promotion, release and retention operations.

The [exemption review](../campaigns/teaching-exemption-recheck.md) owns the six remaining form follow-ups. The [current scorecard](../campaigns/teaching-asset-review/current-coverage.md) counts shared models once and scores their selected lesson files individually.

## Shared Gallery lessons and models

- [AG-GAL-032 · Bring ultrasound tours and assets into Gallery discovery](items/AG-GAL-032-ultrasound-asset-discovery.md) is complete locally, with body-region sweeps, exact reusable revisions and keyframe comparisons.
- [AG-GAL-026 · Consolidate overlapping lessons](https://github.com/qianyizhang/med-assets/blob/234652280d69b56e7e8f54cb0f982f980d21ccde/records/work-items/items/AG-GAL-026-consolidate-overlapping-lessons.md) records the bilingual ovary sequence and shared respiratory route.
- [AG-GAL-027 · Merge reusable organ assets](https://github.com/qianyizhang/med-assets/blob/234652280d69b56e7e8f54cb0f982f980d21ccde/records/work-items/items/AG-GAL-027-merge-reusable-organ-assets.md) records the Cardiac Atlas pilot, tracheal shell and pelvic selections, including their exact exports and learner checks.
- [AG-GAL-028 · Reuse Z atlas components](https://github.com/qianyizhang/med-assets/blob/234652280d69b56e7e8f54cb0f982f980d21ccde/records/work-items/items/AG-GAL-028-reuse-z-atlas-components.md) records the reviewed shared right-arm and salivary selections.

## Part-based lessons

The [right arm](items/AG-GAL-029-right-arm-part-lessons.md), [Head & Neck](items/AG-GAL-030-salivary-part-lessons.md) and [female pelvis](items/AG-GAL-031-pelvic-part-lessons.md) each use two point-and-reveal tasks with the existing teaching exports.

## Cleanup alongside migrations

When a move exposes a deprecated shim, duplicate viewer or superseded build, record its path and disposition in the owning work item's ledger. Retire it in that slice when its readers and recovery are accounted for. If it stays, note who still needs it or what would allow retirement. The teaching and collection milestones keep their place in the campaign. [Retention policy](../../docs/WORKFLOW.md#retention)

- Review old Gallery preview builds when replacing a walkthrough. Compare their consumers and unique build or recovery inputs before pruning directories with identical rendered HTML.
- [AG-GAL-034 · Compact cold Git LFS and clean up local builds](items/AG-GAL-034-compact-lfs-and-repo-hygiene.md) records the merged compaction and verified local cleanup.

- [AG-GAL-008 · Head & Neck](items/AG-GAL-008-retire-head-and-neck-host.md) and [AG-GAL-014 · Airway](items/AG-GAL-014-compact-delivery-and-recovery.md) record the repository-side standalone host retirement.

- [AG-GAL-035 · Retire cold masters from Gallery LFS](items/AG-GAL-035-retire-cold-masters-from-gallery-lfs.md) records the exact FDI31 recovery and the nine active sources held in LFS.

## Repository compaction and governance

The [completed compaction campaign](../campaigns/repository-compaction.md#local-slice-results) records RGC-002 through RGC-006 and RGC-008 through RGC-009. [RGC-001](items/RGC-001-repo-bloat-guardrails.md) covers repository hygiene.

- [RGC-007 · Shared canonical body exteriors and runtime posture transforms](items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) — integrated on local `main`. Three shared torso exports cover the HRA and CT migrations. Wave 2 qualified further HRA breast-part reuse.
- [Asset reconciliation wave 2](../campaigns/asset-reconciliation-wave-2.md) — both batches' asset changes are integrated on local `main`. The [consolidated backup](../campaigns/asset-reconciliation-wave-2.md#slice-2d--consolidated-recovery-preparation) awaits approval of the plan for 34 staged LFS paths.

## Outside the Anatomy Gallery campaign

- [AG-ATL-001 — Re-home the imported atlas packages](items/AG-ATL-001-rehome-imported-atlases.md)
