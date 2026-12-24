---
description: Keep the imported body and heart packages at their original paths.
scope: backlog item
status: stable
last_update: 2026-12-24
document_class: work_record
work_id: AG-ATL-001
work_status: done
work_kind: build
added: 2026-11-20
tags: repository, evidence
depends_on: none
residual_of: none
residual_items: none
---

# AG-ATL-001 — Re-home the imported atlas packages

## Intent

Revisit grouping `body/` and `heart/` under `atlases/` if a future maintainer can show a concrete improvement in use, maintenance or recovery.

## Acceptance

The original proposal allowed closure if the benefit did not justify migration. The existing roots retain their source coordinates, public addresses and archive paths.

## Context and Trade-offs

This item is outside the Anatomy Gallery campaign. Keep the current atlas paths during that work. Opportunistic package-level pruning can proceed when its readers, evidence and recovery have been checked. The [target ownership map](../../../docs/WORKFLOW.md#target-layout) describes the current atlas homes.

## Status History

| Date | Actor | From | To | Reason / evidence |
| --- | --- | --- | --- | --- |
| 2026-11-20 | Maintainer and Codex | — | deferred | Deferred the major atlas move outside the gallery campaign |
| 2026-12-24 | Codex | deferred | done | Closed without migration. The proposed regrouping would save no payload bytes. |

## Decision

Keep the two roots. At `a60384f8`, 377 tracked files were under them and 233 other files mentioned the paths, including original import receipts, delivery bindings and recovery instructions. A common parent changes none of their readers or storage requirements. No path migration or restore conversion is needed.
