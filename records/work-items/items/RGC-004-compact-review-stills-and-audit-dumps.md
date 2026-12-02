---
description: Archive closed review PNGs and legacy raw JSON audit dumps to R2 Object Library and transcode retained active review PNGs to WebP.
scope: storage governance and repository compaction
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-004
work_status: ready
work_kind: build
added: 2026-12-01
tags: repository, transport, evidence
depends_on: RGC-001
---

# RGC-004 · Compact review stills and legacy JSON audit dumps

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`reviews/` is the single largest source of both plain-Git LOC (`240,944` LOC, `20.68 MB`) and non-GLB LFS bytes (`401` asset-review stills totaling `165.7 MiB`, including `257` uncompressed `.png` files, plus `4.4 MB` of plain-Git review SVGs and `4.4 MB` of plain-Git teaching-assessment JPGs). Retroactively apply the [audit-dump retention rule](../../../docs/WORKFLOW.md#retention) and compact or archive closed review media.

## Scope

1. **Historical review stills (`reviews/<asset-reviews>`):**
   - Audit the `401` LFS stills (`165.7 MiB`) with `uv run python tools/verify.py retained` and Gallery/teaching readers.
   - Archive closed/superseded review still sets with cleared public rights into pinned R2 Object Library collection ZIP(s) in [transport/collection-archives.json](../../../transport/collection-archives.json), keeping summary READMEs and recovery commands in Git.
   - For active review plates that must remain tracked in Git LFS, transcode uncompressed `.png` plates to lossless/high-quality `.webp` (updating referencing review records and Gallery pins cleanly).
2. **Legacy raw JSON audit dumps (`>100 KB`):**
   - Audit the ~25 largest legacy raw dumps across `reviews/`, `body/`, `heart/`, and `models/` (such as `frame-results.json` `32.5k` LOC, `authored_morph_samples.json` `17.9k` LOC, `frozen.json` `12.0k` LOC, `normal-only-derivation-audit.json` `10.2k` LOC, `render-evidence.json` `10.0k` LOC, `FINAL_EXPORT_VALIDATION.json` `7.8k` LOC, `MESH_QA.json` `7.2k` LOC, and bulk `measurements.json` dumps).
   - Where no offline consumer needs the raw multi-megabyte dump directly in Git, archive the exact JSON to R2 (or verify deterministic replay) and replace the tracked file with a compact summary ledger + SHA-256 and byte count per [WORKFLOW.md](../../../docs/WORKFLOW.md#retention).
3. **Plain-Git binary outliers:**
   - Migrate or archive the `4` multi-megabyte plain-Git SVGs in `reviews/` (`4.4 MB`) and `83` plain-Git `.jpg` files (`9.93 MB`).

## Acceptance

- [ ] Every archived review still or JSON dump passes `tools/verify.py retained`, public-rights check, anonymous R2 readback, and fresh restore before removal.
- [ ] Active teaching claims, Gallery routes, and `sources/imports/` immutable checksums remain intact and verified.
- [ ] Target reduction: `-120–160 MiB` in LFS (`>= 250` stills archived or transcoded) and `-150,000+` plain-Git JSON LOC; legacy exemptions in `RGC-001` ratcheted down accordingly.
- [ ] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, and Gallery offline checks pass.
