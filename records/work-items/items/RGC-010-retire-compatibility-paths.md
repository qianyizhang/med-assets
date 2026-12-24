---
description: Retire superseded Gallery and ultrasound compatibility paths while preserving current teaching and verification.
scope: repository compaction
status: stable
last_update: 2026-12-24
document_class: work_record
work_id: RGC-010
work_status: done
work_kind: build
added: 2026-12-22
tags: repository, gallery, evidence
---

# RGC-010 · Retire superseded compatibility paths

## Acceptance criteria

For each change, list affected saved links, migrate current readers and remove obsolete tests with the code. Keep evidence for active claims and unresolved defects under the [retention policy](../../../docs/WORKFLOW.md#retention).

- [x] **Gallery Compare** · Retire the old abdomen and head label corrections, rejected oral prototype and superseded bronchial pages from [Compare](../../../sites/anatomy-gallery/app/src/content/gallery/Compare.jsx). Verify current lesson links and exact evidence downloads.
- [x] **Bronchial Stage** · Keep r15 for the first fork. Retire the r14 preset and r07/r09/r13 navigation guarantees. Check [Stage and recovery](../../../sites/anatomy-gallery/tools/verification/bronchial-scenes.mjs), including an explicit unavailable state for old links.
- [x] **Workbench frames** · Record the current frame IDs explicitly for the 55 sweep reviews that infer them from filenames. Compare saved frames and probe placement before removing the [filename parser](../../../sites/workbench/ultrasound/snapshot.py).
- [x] **Worked playback** · Replace [Wave 5B predecessor reconstruction](../../../src/assetkit/ultrasound/worked_scope.py) with a direct check of the current signed inputs. Prove identical routes, bytes, saved frames and holds across all 410 chapters. Reject altered evidence and rehearse [recovery](../../../experiments/ultrasound-sweep/gallery-worked/README.md).

## Status history

| Date | Actor | From | To | Reason |
| --- | --- | --- | --- | --- |
| 2026-12-22 | Codex | — | ready | Follow-up to [tracked asset retirement](../../campaigns/repository-compaction.md#tracked-assets-and-comparison-retirement--2026-12-22) at `6abe9783`. |
| 2026-12-24 | Codex | ready | done | [Local verification and recovery](../../campaigns/repository-compaction.md#compatibility-retirement--2026-12-24) |
