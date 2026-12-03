---
description: Two-batch follow-up asset reconciliation and LFS compaction wave extending ADR 0003 reuse, lean GLB unpinning, and staged consolidated Object Library backup.
scope: post-RGC-007 asset reconciliation, backup staging, and LFS compaction
status: stable
last_update: 2026-12-03
document_class: coordination
---

# Asset reconciliation wave 2 · Low-risk cleanup, ultrasound consolidation & staged backup

**First dispatch:** Slice 1.0 on `codex/assetkit-v2-finish`. The execution and rollback baseline is `c23d9e03`, which includes the completed Slice 1.1 replay repairs. Use the [Batch 1 handoff](asset-reconciliation-wave-2-batch-1-handoff.md) now and the [Batch 2 handoff](asset-reconciliation-wave-2-batch-2-handoff.md) after Batch 1 closeout.

## Destination and baseline

Reduce the number of maintained asset paths and the unique LFS bytes required by the current revision while preserving teaching views, rebuild inputs and recovery. Stage every retired LFS path locally, including Gallery-backed files. At closeout, submit one consolidated Object Library collection for approval. [Retention](../../docs/WORKFLOW.md#retention) · [Storage and delivery](../../transport/README.md)

| Inventory at `c23d9e03` | Value |
| --- | ---: |
| Tracked LFS paths | 2,684 |
| Unique LFS objects and bytes | 2,620 OIDs · 1,157,635,446 B |
| AssetKit assets / revisions / exports | 174 / 286 / 667 |
| Distinct export hashes | 657 |
| Exact duplicate mesh groups | 8 groups · 10 redundant paths · 1.37 MiB across those paths |

The earlier inventory at `21fe4134` has the same LFS totals. Count unique bytes once per OID at each revision. For each slice, report the net difference, paths removed, and the separate totals for backup members and distinct staged blobs. New replacement assets count toward the net footprint. Measure the wave total at closeout. Qualification and replay outcomes determine which candidates can retire.

## Decisions and execution order

1. **Batch split (Q1).** Batch 1 covers backup tooling, identical mesh exports, unused ultrasound exports and GLBs. Batch 2 qualifies HRA and CT replacements, audits pregnancy reuse and closes out the backup. Immutable [import-ledger paths](../../sources/imports/SHA256SUMS) remain under [AG-ATL-001](../work-items/items/AG-ATL-001-rehome-imported-atlases.md).
2. **GLB retirement (Q2, Q6).** Lane A candidates need a replacement assessed for the same teaching task and a disposition for every active reader. Keep both heart r01 exports. Static r01 supplies the r02 repack, and animated r01 supplies Gallery family media. Keep the bronchial r07 → r09 → r13 → r14 → r15 replay chain, the five sole-Gallery GLBs and active rebuild donors. Lane B may move an exact control to `GalleryRecovery` only after verified recovery and replay through its consuming application. Muscle and skeleton stay hydrated until Body Systems passes the Batch 1 clean-checkout test. [Heart repack](../../heart/exterior-presentation/README.md#static-repack-candidate) · [Gallery admissions](../../sites/anatomy-gallery/library-admission.json) · [Bronchial source chain](../../reviews/bronchial_tree/README.md#source-chain-and-technical-limits)
3. **Staging (Q3, Q8).** Implement `add`, `list`, `verify` and `plan-flush` using the tracked `transport/backup-stage.json` ledger and ignored `.local/recovery/backup-stage/blobs/<sha256>`. Verify each hydrated file against HEAD and the index before removing it. Preserve each original path, source commit, public rights evidence, size and digest. The offline gate validates the ledger in a clean checkout. Payload integrity verifies all required local blobs. Before any campaign retirement, prove that the real plan, approved apply, readback and restore paths work across committed deletions. [Archive implementation](../../transport/tools/archive_collection.py) · [Slice 1.0 acceptance test](asset-reconciliation-wave-2-batch-1-handoff.md#slice-10--backup-stage-cli)
4. **Closeout upload (Q4).** Use the staged source mode to build deterministic ZIP chunks of at most 32 MiB. Obtain independent review and explicit human approval of the exact plan hash before the single Object Library apply. Clear the covered entries only after verified readback, fresh restore of every original path and catalog update.
5. **Pregnancy reuse (Q7).** Audit general affine fits. Migrate only physically dimension-preserving placements that pass the current Worked validator and visit-specific teaching checks. Retain size-changing gestational or pathological geometry as independently replayable AssetKit variants. Zero new runtime JS. [Worked validator](../../src/assetkit/ultrasound/schema.py) · [Ultrasound ownership contract](../../docs/ultrasound/refinement-spec.md#wave-5-primary-acquisition) · [ADR 0003](../../docs/adr/0003-universal-atlas-base-and-reuse.md)
6. **Branch and authority (Q5).** Commit locally after independent `astra-high` review returns `Go`. Uploads, Gallery Site writes or deletions, pushing, re-sorting commits, and merging require their applicable explicit authorization.

| Slice | Work | Acceptance |
| --- | --- | --- |
| **1.0 · Backup stage** | Implement and exercise staging in an isolated fixture. | Real approved-plan reconstruction after deletion. Every original path restores. Only the remote service is faked. |
| **1.1 · Complete at baseline** | `c23d9e03` repaired renal and HRA Worked replay and pinned the verified controls. | Carry the repair and its regression coverage forward. |
| **1.2 · Exact duplicates** | Consolidate eight mesh groups onto one owner per digest. | Ten fewer paths, **0 B unique LFS savings**, identical served mesh bytes. |
| **1.3 · Unused meshes** | Check the named ultrasound candidates against every retained reader. | Exercise migrated readers and preserve active rebuild donors. |
| **1.4 · GLBs** | Qualify each Lane A and Lane B candidate separately. | Gallery teaching views pass. Body Systems replay passes for any migrated control. Record retained candidates. |
| **2A · HRA** | Qualify shared mammary lobes, breast fat and lactiferous ducts on both routes. Keep the nipple variant. | Preserve contact, cuts and outlines, rebuild Worked fat, review matched views and re-seal. |
| **2B · CT** | Qualify shared s1233 liver and ribs and s1127 trachea. | Preserve sections, shadows, Worked replay and cold-load limits. |
| **2C · Pregnancy** | Audit 12 Worked visits and migrate qualifying placements. | Pass schema, calipers, contours and playback. A documented zero-migration result is valid. |
| **2D · Backup** | Audit the exact staged plan, obtain approval and apply once. | Verify anonymous chunk readback, member-by-member fresh restore, catalog and empty ledger. |

## Required repository gates (every slice)

Run all six gates before committing any slice (record exact commit SHA, unique LFS byte delta, and staged backup count):

```sh
uv run python tools/verify.py offline
uv run python tools/verify.py payload-integrity
uv run pytest src/assetkit/tests -q
uv run assetkit validate
uv run assetkit review check
uv run pre-commit run --all-files
```

For ultrasound slices (1.2, 1.3, 2A–2C), also run:

```sh
npm --prefix packages/ultrasound-runtime test
```

## Non-scope future investigation

- **Cloudflare Worker R2-side incremental backup repackaging (out of scope for Wave 2):** Currently `archive_collection.py` builds 32 MiB ZIP archives locally and uploads whole chunks to Object Library. Investigate adding an authenticated, owner-scoped endpoint on the Object Library Cloudflare Worker (using its native R2 bucket binding) so future waves can upload only incremental content-addressed blobs and let the Worker assemble/repackage organized collection archives server-side inside R2 — saving local upload bandwidth while keeping R2 collections tidy and verifiable. Keep this strictly separate from Wave 2 execution.
