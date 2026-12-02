---
description: Convert remaining Wave 5B worked-slicer visit declarations to v2, standardize governance ledgers on sorted 1-entry-per-line JSON, and document the single-source-of-truth contract.
scope: repository compaction and governance
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-002
work_status: done
work_kind: build
added: 2026-12-01
tags: repository, evidence
depends_on: RGC-008
---

# RGC-002 · Compact visit and governance formats

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Reduce whitespace and field repetition in high-churn declarations and standardize governance ledger serialization without breaking existing `JSON.parse` / `json.loads` consumers.

At `23465228`, the 21 Wave 5C–5E visits already used compact schema `v2`. The 11 Wave 5B visits still used `v1` (`32,374` LOC across 11 `visit.json` files, led by `abdomen-survey` at `11,248` LOC / `380 KB` and `abdomen-limited-pancreas` at `8,960` LOC / `300 KB`). Use baseline commit `23465228` and Wave 5 commit `bc7685d4` for rollback. Convert all 11 legacy Wave 5B visits to `v2` and re-seal the canonical Worked receipt in place with bit-identical delivered routes and member-hash proof.

## Scope

1. **Convert all 11 Wave 5B `worked_slicer` `visit.json` files from `v1` → `v2`:**
   - Migrate `abdomen-biliary-stone`, `abdomen-limited-pancreas`, `abdomen-renal-obstruction`, `abdomen-survey`, `breast-axillary-node`, `breast-limited`, `breast-retroareolar-cyst`, `breast-supplemental-screening`, `thyroid-limited`, `thyroid-nodule`, and `thyroid-normal` onto the existing `v2` compact format ([`worked_slicer.compact`](../../../experiments/ultrasound-sweep/worked_slicer/compact.py) expands declarations for the overlay and validation readers).
   - Verify every converted visit expands to the exact same runtime payload and produces bit-identical served acquisition bytes and member hashes before re-sealing the canonical Worked receipt against `main@23465228`.
   - Ratchet down the corresponding `legacyText` exemptions in [transport/repo-hygiene.json](../../../transport/repo-hygiene.json) once the converted visits fall below the `RGC-001` thresholds.
2. **Sorted 1-entry-per-line valid `.json` for governance ledgers (no `.jsonl`, no filename changes):**
   - Standardize the serializers and deterministic format checks for:
     - [sites/anatomy-gallery/app/src/content/assets/delivery-index.json](../../../sites/anatomy-gallery/app/src/content/assets/delivery-index.json) (`11,409` LOC / `706 KB`),
     - [reviews/teaching-assessments/current-assessments.json](../../../reviews/teaching-assessments/current-assessments.json) (`5,645` LOC / `282 KB`), and
     - [sites/anatomy-gallery/library-admission.json](../../../sites/anatomy-gallery/library-admission.json) (`7,136` LOC / `240 KB`).
   - Keep all three as valid `.json` files (preserving every Python and Node/Astro reader unchanged) with deterministic sorted keys and compact 1-record-per-line formatting; add a negative/drift test confirming non-canonical formatting is detected and round-trip parsed JSON equality is exact.
   - Ratchet down `transport/repo-hygiene.json` `legacyText` bounds for any compacted ledger.
3. **Single-source-of-truth governance contract:**
   - Document in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md) the owners of package declarations, Library admission and public delivery routes. Gallery copies its source `delivery-index.json` to `r2-trial.json`. The accepted assessment catalog (`current-assessments.json`) holds review decisions and attribution. The teaching register and scorecard are generated from accepted assessments and maintained selections. Preserve these ownership boundaries when formatting the ledgers and keep package metadata with its owner.

## Acceptance

- [x] All 11 Wave 5B `visit.json` files use schema `v2`, reduce combined Wave 5B visit LOC by `>= 75%`, expand to identical runtime payloads, and re-seal the canonical Worked receipt with bit-identical delivered routes and member hashes against `main@23465228`.
- [x] `delivery-index.json`, `current-assessments.json`, and `library-admission.json` use valid sorted 1-entry-per-line `.json` with exact parsed equivalence, deterministic formatting/drift checks, and passing Python + Node/Gallery readers.
- [x] `transport/repo-hygiene.json` exemptions are ratcheted down for compacted visits and ledgers; [docs/WORKFLOW.md](../../../docs/WORKFLOW.md) documents the authored-vs-derived governance contract.
- [x] `uv run assetkit validate`, `uv run assetkit review check`, `uv run python tools/verify.py offline`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

Independent Astra High review returned **Go** on staged patch `7eb7ae59` over `caf24287`. The 11 Wave 5B visits fell from 32,374 to 6,429 lines. All 11 expanded to exactly the same ordered runtime inputs. The overlay producer reproduced 182 distinct route payloads, including 33 HTML documents, against the accepted Wave 5B Batch 3 overlay and the original declarations. A fresh canonical freeze and restore matched all 9,901 routes and 2,700 archive members against `23465228`. The current Worked receipt is `d7eb5da0973fced5bfa468bf2bd5bb08e3fd9a42a0b04bc4f330e84c7749a35c`. The exact historical Wave 5B package replay passed from `23465228`.

The delivery index, assessment catalog and Library admission ledgers fell from 24,190 to 1,773 lines with exact parsed equality in Python and Node. The shared encoder covers teaching promotion, Gallery's Library admission planner and the Body Systems delivery-index writer. The offline verifier checks formatting drift. Five `legacyText` exemptions were retired. The delivery index remains exempt from the general byte cap with tighter limits.

[Independent review](../../../.artifacts/repository-compaction/RGC-002/independent/README.md) · [Real Wave 5B overlay comparison](../../../.artifacts/repository-compaction/RGC-002/orchestrator/acquisitions-current.json) · [Builder evidence](../../../.artifacts/repository-compaction/RGC-002/builder/README.md) · [Final staged gate receipt](../../../.artifacts/repository-compaction/RGC-002/closeout-gates/receipt.json)
