---
description: Compact cold Git LFS payloads into R2 Object Library, add LFS/hygiene guardrails, perform bounded code/doc layout polish, and reclaim local scratch after AG-GAL-033 lands on main.
scope: storage governance and repository hygiene
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-034
work_status: wip
work_kind: build
added: 2026-11-29
tags: repository, transport, gallery
depends_on: AG-GAL-033
---

# AG-GAL-034 — Compact cold Git LFS, add hygiene guardrails, and polish code/doc layout

**Owner** · Repository maintainer, after [AG-GAL-033](AG-GAL-033-reconcile-asset-governance-branch.md) merged to `main` (`99f68a79`, PR #263).

After `AG-GAL-033` evicted the 30 derived ultrasound playback ZIPs (~154 MiB), the Slice 34B baseline carried 2,049 LFS paths. Review stills, atlas masters and large model exports were the main candidates for compaction. The local scratch audit estimated about 36 GB under `.artifacts/`.

This item executes the post-merge [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), enforces the [Git LFS lifecycle governance rules](../../../transport/README.md#git-lfs-lifecycle-governance), and applies bounded non-breaking layout polish without rewriting published `main` history or moving load-bearing asset trees.

## Slice 34A · Completed on `main` (2026-11-30)

- **Automated LFS guardrails:** Added [transport/lfs-policy.json](../../../transport/lfs-policy.json) enforced by `tools/verify.py offline` (plus negative tests in `tests/test_lfs_governance.py`), rejecting new `*.zip` LFS entries, unexempted LFS files `>= 15 MiB`, size growth beyond exempted bounds, and stale exemptions.
- **Read-only local hygiene utility:** Added `tools/cleanup_local.py` (dry-run only; tested in `tests/test_cleanup_local.py`) reporting `.artifacts/` age/size, `sites/anatomy-gallery/.local/` builds, and optional `git lfs prune --dry-run --verify-remote`.
- **Bounded doc layout polish:** Grouped ultrasound campaign docs into [docs/ultrasound/asset-map.md](../../../docs/ultrasound/asset-map.md) and [docs/ultrasound/refinement-spec.md](../../../docs/ultrasound/refinement-spec.md) and updated all links.
- **Path-stability decision (`lib/med_assets/`):** Retained `lib/med_assets/` at its existing path because `experiments/ultrasound-sweep/gallery-worked/receipt.json`, `models/nuchal_translucency_ultrasound/asset.record.json`, `tools/verify_recipe_dependencies.py`, and 35+ scripts pin `lib/med_assets/` directly; moving it would violate path stability for purely cosmetic benefit.

## Slice 34B · Cold LFS compaction

The audited base is `5b2a9b059cdcd08811261164f9ef1f6de51a4b00`. Applied the eligibility rules for public redistribution, active readers and verified recovery before removing any live paths. The original 550–750-path estimate was outside the named scope. Removing every candidate would still have left 1,031 paths, including active payloads.

| Git LFS inventory | Tracked paths | Payload bytes |
| --- | ---: | ---: |
| Base | 2,049 | 1,175,445,681 |
| Compacted branch | 1,982 | 1,149,935,445 |
| Archived | 67 | 25,510,236 |

| Batch | Archived | Retained |
| --- | --- | --- |
| Legacy ultrasound | Two modeled carotid documentation plates, 100,300 bytes, in `ultrasound-legacy-reviews`. | 514 paths. Study assembly verifies 431 Development witnesses by digest. Acquired reference plates and runtime review images also have study readers. |
| Historical reviews | 65 stills, 25,409,936 bytes, in `historical-reviews-2026-01`. | 418 paths covered by Gallery, teaching, tests, recipes, transport or recovery pins, or with unresolved public rights or cold status. |
| Atlas masters and large model exports | Zero. | Seven Blender masters and twelve GLBs have current Gallery, AssetKit, teaching, recipe or recovery references. The FDI31 layered GLB in the review batch remains a named comparison download and a pinned recovery object. |

The [archive catalog](../../../transport/collection-archives.json) pins both immutable ZIP identities and their original-path member manifests. The review packages are adrenal r04 and r05, the kidney location prototype, HRA ovary–tubal r01, ulnar elbow r01, pharynx/larynx visibility and the skin navigation trial. Reuse terms and source attribution travel in the per-member records. The corresponding READMEs describe recovery and link to existing copies of figures.

The source revision and published Git history remain available for rollback. The verified local ZIP copies are retained under `.artifacts/ag-gal-034b/final-sync/collections/` for recovery and must be preserved during Slice 34C. The first carotid upload remains in Object Library. The catalog pins its replacement with publicly resolvable attribution links and identical payload bytes.

### Verification

- Anonymous SHA-256 readback passed for both pinned ZIPs. The repeat sync sent zero upload requests. Fresh restores returned all 67 files with the sizes and hashes from the original LFS pointers. A local restore refused conflicting bytes.
- AssetKit tests, catalog validation, teaching review, the offline repository gate and hydrated payload integrity passed on the staged compaction.
- The offline Gallery build served all 340 declared image and model routes with the study server stopped. The 27 original public Gallery URLs indexed for archived files returned their original bytes.
- Chrome verified Library discovery and exact downloads in the hydrated preflight checkout with all 67 retired paths absent. The staged build exposes the same image and model identities. Collections, static reviews, refinement plates, teaching targets, Ultrasound and the shared ovary lesson passed against the staged build. The Collections fixture reads the score portion of a scoped label when checking rating sort. Its original assumption about bare labels also failed on the baseline.

## Slice 34C · Local disk cleanup (deferred to last)
- Run after remote verification and merge: audit and prune obsolete `.artifacts/` staging trees (~36 GB) and superseded `sites/anatomy-gallery/.local/` builds (~550+ MB) using `tools/cleanup_local.py`, then run `git lfs prune --verify-remote` (~222 MB local LFS cache) and record space reclaimed.

## Acceptance
1. [x] `tools/verify.py offline` enforces `transport/lfs-policy.json` (`*.zip`, `>= 15 MiB`, and stale-exemption checks) with negative unit tests, `tools/cleanup_local.py` passes unit tests, and `docs/ultrasound/` links pass offline verification.
2. [x] Every new R2 Object Library archive pinned in `transport/collection-archives.json` is cleared for public access, passes full-byte readback, and restores cleanly into a fresh directory via `transport/tools/restore_collection.py`.
3. [x] Every retired path was audited with `uv run python tools/verify.py retained <path>` and checked for additional study and Gallery readers. All retired files fall below the exemption threshold. The remaining exemptions record the named uses.
4. [x] All repository gates (`uv run pytest src/assetkit/tests -q`, `uv run assetkit validate`, `uv run assetkit review check`, `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`) pass after Slice 34B.
5. [ ] Local cleanup (Slice 34C) runs last only after remote recovery is confirmed, preserving active receipts and recovery bundles.
