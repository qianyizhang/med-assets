---
description: Allow AssetKit records to reference verified R2 or Gallery recovery locators for historical predecessors and archive superseded model GLBs from Git LFS.
scope: storage governance and LFS compaction
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-005
work_status: ready
work_kind: build
added: 2026-12-01
tags: repository, transport, gallery
depends_on: RGC-001
---

# RGC-005 · Unchain and prune superseded model GLBs in LFS

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`.glb` files account for `579.9 MiB` (**50% of all LFS bytes**), and **43 of 61** model packages carry more than one GLB in LFS (`112 / 130` model GLBs = `400.4 MiB`, e.g. `bronchial_tree` holds 6 GLBs totaling `46.2 MiB`). Iterative refinements currently pin each previous export as a live tracked LFS `source` in `asset.record.json`, preventing retirement of superseded checkpoints. Separate provenance pins from live checkout presence.

## Scope

1. **AssetKit & verifier contract update:**
   - Extend `asset.record.json` `sources` (and `src/assetkit/` + `tools/verify.py`) to accept an external verified recovery locator (a pinned [collection-archives.json](../../../transport/collection-archives.json) member or immutable Gallery `/assets/<sha256>/<name>` pin, following the exact pattern proven on FDI31 in [AG-GAL-035](AG-GAL-035-retire-cold-masters-from-gallery-lfs.md)) with exact `sha256` and `bytes`, without requiring the historical file to stay checked out in Git LFS.
2. **Bounded GLB compaction audit:**
   - Audit all 43 multi-GLB packages with `uv run python tools/verify.py retained`, keeping the canonical editable master and active Gallery/teaching export(s) in Git LFS while identifying superseded intermediate revisions (`r01..rN-1`) and Gallery-backed comparison sources eligible for retirement.
   - Archive eligible superseded GLBs (not already hash-served by Gallery) into pinned R2 Object Library collection ZIP(s) with verified full-byte readback and clean restore, then retire the live LFS pointers in bounded batches.
3. **Deduplicate identical LFS OIDs:**
   - Audit the `59` duplicate-path LFS pointers (identical SHA-256 at multiple paths) and collapse redundant copies where consumers can reference one canonical owner.

## Acceptance

- [ ] `assetkit validate`, `assetkit review check`, and `tools/verify.py offline` validate external recovery-pinned historical sources and reject missing/mismatched digests or unpinned archive keys.
- [ ] Every retired GLB has verified full-byte recovery (R2 archive restore or Gallery `/assets/<sha256>/...` readback) before removal, and all Gallery Library/Compare/lesson consumers pass offline and hydrated checks.
- [ ] Target reduction: retire `>= 50` superseded LFS GLBs (`-150–250 MiB`) and reduce duplicate LFS OID paths; prune stale entries from [transport/lfs-policy.json](../../../transport/lfs-policy.json).
- [ ] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, and `uv run pytest src/assetkit/tests -q` pass.
