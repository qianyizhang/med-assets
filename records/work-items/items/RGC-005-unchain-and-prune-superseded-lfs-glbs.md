---
description: Allow AssetKit records to reference schema-validated R2 or Gallery recovery locators for historical predecessors, archive superseded model GLBs via the dry-run backup scaffold, and collapse safe post-compaction duplicate LFS OIDs.
scope: storage governance and LFS compaction
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-005
work_status: done
work_kind: build
added: 2026-12-01
tags: repository, transport, gallery
depends_on: RGC-001, RGC-009
---

# RGC-005 · Unchain and prune superseded model GLBs in LFS

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`.glb` files account for roughly half of all LFS bytes, and most multi-revision model packages carry multiple GLBs in live LFS because iterative refinements pin each previous export as a live tracked LFS `source` in `asset.record.json`. Separate historical provenance pins from live checkout presence while keeping active editable masters and maintained exports hydrated in Git LFS.

## Scope

1. **AssetKit & verifier external recovery-pin contract:**
   - Extend `asset.record.json` `sources` (and `src/assetkit/` + `tools/verify.py`) with a strict schema-validated external `recovery` locator accepting either:
     - a pinned [transport/collection-archives.json](../../../transport/collection-archives.json) collection key + exact member path, or
     - an immutable Gallery `/assets/<sha256>/<name>` pin (following the FDI31 pattern proven in [AG-GAL-035](AG-GAL-035-retire-cold-masters-from-gallery-lfs.md)).
   - Require exact `sha256` and `bytes` on every external recovery pin; fail validation on unknown archive keys, missing/mismatched member digests, or malformed locators (backed by negative unit tests).
2. **Bounded GLB retention audit & dry-run gated archival:**
   - Audit all multi-GLB model packages with `tools/verify.py retained`:
     - **Keep in live Git LFS:** each package's canonical editable master (`.blend`/source), active Gallery/teaching export(s), and any active local-only comparison source without immutable Gallery hash backing.
     - **Eligible to archive/retire:** superseded intermediate checkpoints (`r01..rN-1`) and already-hash-served Gallery comparison sources whose consumers resolve via Gallery or recovery pins.
   - Use the [campaign retention decisions](../../campaigns/repository-compaction.md#retention-decisions) for obsolete checkpoints. Before disposal, obtain the grouped Go and confirm that each remaining source, recipe and review pin resolves. For GLBs requiring cold recovery without an existing hash-served Gallery copy, run `transport/tools/archive_collection.py plan` (`plan.json` + `plan.md`) in bounded batches. After independent Go on the exact plan, run hash-pinned `apply`, verify anonymous readback and a fresh `restore_collection.py` restore, update `asset.record.json` external recovery pins, and retire the live LFS pointers.
3. **Collapse safe post-`RGC-003`/`004` duplicate LFS OIDs:**
   - Re-inventory duplicate-path LFS OIDs remaining after `RGC-003` and `RGC-004` (56 duplicate OIDs / 68 extra paths existed before Phase B, many inside `experiments/ultrasound-sweep/development/`).
   - Collapse redundant copies only where same-owner or verified-safe consumers can share one canonical path; leave cross-format pairs (such as `experiments/ultrasound-sweep/cardiac/torso/*.raw` vs `models/cardiac_echo_chest/exports/r01/*.mesh`) untouched unless reader checks prove safe sharing.

## Acceptance

The [campaign authorization](../../campaigns/repository-compaction.md#execution-authorization) places human review at campaign closeout.

- [x] `assetkit validate`, `assetkit review check`, and `tools/verify.py offline` validate external `recovery`-pinned historical sources and pass negative tests rejecting unknown archive keys, mismatched `sha256`/`bytes`, or missing members.
- [x] Each new Object Library batch passed `archive_collection.py plan` (`plan.json` + `plan.md`), independent Go on the exact plan, hash-pinned `apply`, anonymous readback and fresh restore before LFS retirement. For existing Gallery-backed sources, verify exact bytes from the immutable route before retirement.
- [x] Active editable masters, active Gallery/teaching exports, and active local-only comparison sources remain in Git LFS; Gallery Library/Compare/lesson offline and hydrated checks pass.
- [x] Report actual paths retired, net unique LFS bytes saved and why groups were retained against the forecast of 50 GLBs and 150–250 MiB. Collapse safe duplicate paths and prune stale exemptions from [transport/lfs-policy.json](../../../transport/lfs-policy.json).
- [x] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

- Added source-only recovery locators for exact Object Library members and immutable Gallery downloads. The verifier checks the declared historical path, size and digest, the archive membership or public route, and any local bytes. Artifact and export checks retain their local storage requirements. Validation exercises actual manifest pins from both campaign archives.
- Archive apply records the exact embedded member manifest after an anonymous readback and fresh restore. Restore checks the recorded manifest hash. Matched retries reuse the verified object and preserve the catalog and member pin. Added the verified member manifest for the existing heart and lymph frame archive.
- Independently approved the seven Gallery-backed October metadata-cleanup exports for bladder, brain, bronchial tree, both kidneys, liver and pancreas. All seven anonymous downloads matched before removal. The regular fetch CLI recovered all seven again with their original paths absent. Library, package search and impact still resolve the legacy identity. Upload planning excludes these delivery-only models.
- Consolidated two same-owner pregnancy witness aliases. Both named review records resolve the same exact live before and after bytes. This removes two redundant paths with zero unique LFS savings. Rebound the current Wave 5 review lock and verified all 215 pins. The shared archive reader and manifest helper are sealed in the canonical Worked receipt. Rebuilt all 9,901 route identities and 2,700 archive members exactly.
- The audit covered 112 GLBs in 43 multi-GLB packages. The seven historical models account for 15,183,752 unique LFS bytes saved, around 14.5 MiB. Kept the remaining named replay, source, teaching and comparison files. The only unpublished non-native historical candidate is required by the active bronchial r14-to-r15 rebuild. No new model archive was eligible. Duplicate OIDs fell from 54 to 52 and extra paths from 66 to 64. Existing LFS policy exemptions still apply to their retained files.
- Corrected the historical bladder entry’s source attribution to an authored schematic. Updated accounting links and the transport fetch example for retired paths. Removed six singleton Gallery aliases that repeated their primary paths. The normalized index retains the same path bindings and the hygiene limit is smaller.

### Verification

The ordinary offline Gallery candidate kept all 11,718 route identities and the exact study catalog. The final pinned loopback served all seven original GLBs byte for byte with their checkout paths absent. The Git LFS pointer inventory, immutable import audit, recovery failure tests and all final gates are retained under `.artifacts/repository-compaction/RGC-005/`.

Astra High returned implementation Go on staged patch `4f7bacf2d4a54e2aa0b992960e9e31edb1e73d3d3df2d322b33e5c92cf21ad5e` from `3c811a17`. Browser Library, Compare, the six layer lessons, Ultrasound Development and Worked passed. The Workbench normal builder reads a committed checkpoint. Its post-commit receipt sits alongside the candidate route comparison and gates.
