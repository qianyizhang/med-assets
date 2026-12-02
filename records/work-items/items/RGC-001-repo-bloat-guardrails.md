---
description: Enforce automated text/JSON/binary hygiene guardrails in offline verification and default local overlay workflows to APFS cloning.
scope: repository compaction and governance
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-001
work_status: done
work_kind: build
added: 2026-12-01
tags: repository, transport
depends_on: AG-GAL-034
---

# RGC-001 · Repository bloat and hygiene guardrails

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Extend [transport/lfs-policy.json](../../../transport/lfs-policy.json) and `tools/verify.py offline` so new commits cannot silently reintroduce multi-megabyte JSON dumps, uncompressed PNG review stills, plain-Git JPEGs/oversized SVGs, or Python scripts inside `records/`. Also prevent repeated ~550 MiB uncloned local scratch exports during Wave 5B+ overlay workflows.

## Scope

1. **Repo hygiene policy (enforced in `tools/verify.py offline` with negative tests):**
   - Cap newly added tracked `.json` / text data files (e.g. `<= 250 KB` or `<= 2,500` LOC) with an explicit, shrinkage-enforced legacy exemption list (no growth beyond exempted bounds, fail on stale exemptions).
   - Reject new `.py` files under `records/` (exempt only active tested scripts such as `records/campaigns/teaching-asset-review/coverage.py` until retired in `RGC-006`).
   - Reject new `.png` files under `reviews/` and `experiments/ultrasound-sweep/development/` in Git LFS (require `.webp` or a pinned R2 Object Library archive).
   - Cap new plain-Git `.svg` size (e.g. `<= 250 KB`, exempting current legacy outliers).
2. **Binary attribute hygiene:**
   - Update [.gitattributes](../../../.gitattributes) so new `*.jpg` / `*.jpeg` assets do not land in plain Git (`83` plain-Git `.jpg` files = `9.93 MB` at baseline) without disturbing existing tracked blobs until migrated.
3. **Local scratch cloning by default:**
   - Support or auto-reuse a verified `--portable` base player (cloned via `lib/med_assets/copy_tree.py`) in `worked_slicer.overlay` workflows and document it in Wave 5B replay commands so routine smoke/candidate/replay runs share APFS extents instead of writing ~560–630 MiB per run.

## Acceptance

- [x] `tools/verify.py offline` enforces indexed hygiene with negative unit tests for the text limits, stale exemptions, records Python, scoped PNGs, plain SVG and new JPEG attributes.
- [x] The explicit legacy exemptions preserve the existing JPEG blobs and ratchet down with approved legacy compaction.
- [x] The Wave 5C assembler caches the verified portable baseline by manifest digest. On APFS the clone shares sampled extents, and a clean export remains available.
- [x] Offline, hydrated payload integrity and AssetKit tests passed. [Wave 5C Phase 0 evidence](../../campaigns/ultrasound-refinement/wave-5c/pretrial.md#phase-0)
