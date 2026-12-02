---
description: Compact dense worked-slicer visit declarations and generated governance indexes while defining a single-source-of-truth contract.
scope: repository compaction and governance
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-002
work_status: ready
work_kind: build
added: 2026-12-01
tags: repository, evidence
depends_on: none
---

# RGC-002 · Compact visit and governance formats

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Eliminate whitespace and field-repetition inflation in high-churn JSON formats before Wave 5B Batch 3 and later campaigns expand them further, and clarify which governance ledgers are authored sources versus compact generated artifacts.

## Scope

1. **Compact `worked_slicer` `visit.json` schema (`25,648` LOC across 7 visits at baseline; `abdomen-survey/visit.json` alone is `11,248` LOC / `380 KB`, 51% whitespace):**
   - Hoist repeated per-chapter probe/sector defaults (`fieldDepthMm`, `fieldWidthMm`, `lensRadiusMm`, `sectorHalfAngleDeg`, shared `width`/`beam`, path templates `scan-NN.webp` / `overlay-NN.webp`) to chapter level.
   - Serialize per-frame pose entries compactly (inline 3-element vectors / 1-line-per-frame rows) while expanding to the exact same runtime payload in `worked_slicer.overlay` and `worked_slicer.schema`.
2. **Compact serialization for large generated/index ledgers:**
   - Adopt sorted 1-entry-per-line JSON (or JSONL) for generated or flat-map governance indexes such as `delivery-index.json` (`11,410` LOC), `current-assessments.json` (`5,646` LOC), and `library-admission.json` (`7,137` LOC) where readers consume parsed JSON, cutting line count and diff noise without changing semantics.
3. **Single-source-of-truth governance contract:**
   - Document in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md) which records are authored (`asset.record.json`, teaching review ledger, `library-admission.json`) versus derived/generated (`delivery-index.json`, scorecard), and avoid splitting per-package metadata across redundant sidecar JSONs (`gallery-card.json`, `provenance.json`, `inputs.json`, `record.json`).

## Acceptance

- [ ] Compacted `visit.json` schema reduces total `visit.json` LOC by at least 75% and produces byte-identical assembled overlay outputs (`routes.json` and `overlay-receipt.json`) for existing visits.
- [ ] Updated serializers for generated governance ledgers preserve exact parsed semantics and pass all AssetKit, teaching-review, and Gallery offline checks.
- [ ] `uv run assetkit validate`, `uv run assetkit review check`, `uv run python tools/verify.py offline`, and `uv run pytest src/assetkit/tests -q` pass.
