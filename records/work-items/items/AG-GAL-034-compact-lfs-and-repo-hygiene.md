---
description: Compact cold Git LFS payloads into R2 Object Library, add LFS/hygiene guardrails, perform bounded code/doc layout polish, and reclaim local scratch after AG-GAL-033 lands on main.
scope: storage governance and repository hygiene
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-034
work_status: done
work_kind: build
added: 2026-11-29
tags: repository, transport, gallery
depends_on: AG-GAL-033
---

# AG-GAL-034 — Compact cold Git LFS, add hygiene guardrails, and polish code/doc layout

**Owner** · Repository maintainer, after [AG-GAL-033](https://github.com/qianyizhang/med-assets/blob/234652280d69b56e7e8f54cb0f982f980d21ccde/records/work-items/items/AG-GAL-033-reconcile-asset-governance-branch.md) merged to `main` (`99f68a79`, PR #263).

After `AG-GAL-033` evicted the 30 derived ultrasound playback ZIPs (~154 MiB), the Slice 34B baseline carried 2,049 LFS paths. Review stills, atlas masters and large model exports were the main candidates for compaction. The local scratch audit estimated about 36 GB under `.artifacts/`.

This item executes the post-merge [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), enforces the [Git LFS lifecycle governance rules](../../../transport/README.md#git-lfs-lifecycle-governance), and applies bounded non-breaking layout polish without rewriting published `main` history or moving load-bearing asset trees.

## Slice 34A · Completed on `main` (2026-11-30)

- **Automated LFS guardrails:** Added [transport/lfs-policy.json](../../../transport/lfs-policy.json) enforced by `tools/verify.py offline` (plus negative tests in `tests/test_lfs_governance.py`), rejecting new `*.zip` LFS entries, unexempted LFS files `>= 15 MiB`, size growth beyond exempted bounds, and stale exemptions.
- **Read-only local hygiene utility:** Added `tools/cleanup_local.py` (dry-run only; tested in `tests/test_cleanup_local.py`) reporting `.artifacts/` age/size, `sites/anatomy-gallery/.local/` builds, and optional `git lfs prune --dry-run --verify-remote`.
- **Bounded doc layout polish:** Grouped ultrasound campaign docs into [docs/ultrasound/asset-map.md](../../../docs/ultrasound/asset-map.md) and [docs/ultrasound/refinement-spec.md](../../../docs/ultrasound/refinement-spec.md) and updated all links.
- **Path-stability decision (`lib/med_assets/`):** Retained `lib/med_assets/` at its existing path because `experiments/ultrasound-sweep/gallery-worked/receipt.json`, `models/nuchal_translucency_ultrasound/asset.record.json`, `tools/verify_recipe_dependencies.py`, and 35+ scripts pin `lib/med_assets/` directly; moving it would violate path stability for purely cosmetic benefit. The later [RGC-008 slice](RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md) migrated these pins and verified exact playback before relocating the toolkit.

## Slice 34B · Cold LFS compaction

Shipped to `main` in [PR #264](https://github.com/qianyizhang/med-assets/pull/264), merge `7fd0a80ba2a47e754e0d95fdb0c2f3554cd1de30`. [Hosted offline CI](https://github.com/qianyizhang/med-assets/actions/runs/46348553286) passed on `9c21dd0b`. The merge tree matched the tested PR tree.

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

The source revision and published Git history remain available for rollback. The verified ZIP copies and selected receipts now live under `.artifacts/recovery-cache/`. The first carotid upload remains in Object Library. The catalog pins its replacement with publicly resolvable attribution links and identical payload bytes.

### Verification

- Anonymous SHA-256 readback passed for both pinned ZIPs. The repeat sync sent zero upload requests. Fresh restores returned all 67 files with the sizes and hashes from the original LFS pointers. A local restore refused conflicting bytes.
- AssetKit tests, catalog validation, teaching review, the offline repository gate and hydrated payload integrity passed on the staged compaction.
- The offline Gallery build served all 340 declared image and model routes with the study server stopped. The 27 original public Gallery URLs indexed for archived files returned their original bytes.
- Chrome verified Library discovery and exact downloads in the hydrated preflight checkout with all 67 retired paths absent. The staged build exposes the same image and model identities. Collections, static reviews, refinement plates, teaching targets, Ultrasound and the shared ovary lesson passed against the staged build. The Collections fixture reads the score portion of a scoped label when checking rating sort. Its original assumption about bare labels also failed on the baseline.

## Slice 34C · Local disk cleanup

Completed on 2026-11-30 from the verified merge. A fresh restore from the merged catalog reproduced all 67 archived payloads before cleanup.

| Local cleanup | Verified result |
| --- | --- |
| Scratch and Gallery builds | Removed eight byte-identical duplicate build or restore trees. Five installations with identical lockfiles and dependency bytes now resolve through the retained Gallery install. The superseded `ultrasound-abdomen-first` preview was removed after a fresh extraction of its separate 25,944,096-byte local archive reproduced its files, modes and symlinks. |
| Space | The 14 retired paths accounted for 5,162,313,970 logical bytes and 4,821,237,760 allocated file bytes before deletion. The volume reported 4,096,000,000 additional available bytes during the scratch cleanup. |
| Git LFS cache | Remote-verified prune removed three objects totaling 323,712 bytes after full downloads into an empty LFS store. It preserved 309 candidates totaling 151,973,200 bytes that lacked verified GitHub copies. |

The hydrated payload gate passed with all 1,982 current LFS paths. The offline Gallery reproduced the verified Slice 34B HTML and three manifests byte-for-byte and served all 340 declared image and model URLs with the study server stopped.

Selected receipts now live under `.artifacts/recovery-cache/deep-clean/earlier-receipts/ag-gal-034c/`. The subsequent deep clean retired the superseded trial preview archive. The scratch receipt SHA-256 is `24f81fe02e0b39cf93477ccb83f7cfd4980d49b44b055a8f1d87a52e38b08dae`. The LFS receipt SHA-256 is `31fafced591da4fdaea9bc451e6d1cb865766155bf0c1d871202fa1e1ef0c2e8`. The preview archive SHA-256 is `ffd87926b8e89b759abef0a59be17084688bc5a2d77ed4f25ec9975c0f8d7d92`.

## Deep-clean follow-up · 2026-11-30

| Area | Verified result |
| --- | --- |
| Local scratch | Removed 172 entries from `.artifacts/`. The volume gained 36,864,000,000 available bytes during this step. Kept the verified collection ZIPs, dental inputs and receipts, plus a private Git and payload recovery bundle. |
| Gallery build cache | Removed 31 entries accounting for 468,091,261 logical bytes. The volume gained 409,600,000 available bytes during this step. Kept `app`, `gallery-candidate`, `publication` and `recovery`, including the pinned framework ZIP, Three.js inputs and original snapshot. |
| Git refs and LFS | Removed six local and four remote retired branches, expired reflogs and collected unreachable Git objects. Purged 550 local LFS objects totaling 424,997,212 logical bytes. Verified hydrated bytes for all 1,982 main paths and 1,944 distinct LFS identities. |

The before and after audits, recovery verification and deletion receipts are
under `.artifacts/recovery-cache/deep-clean/`. The corresponding Gallery work
retired the six former host dependencies. The master and comparison follow-up
is [AG-GAL-035](AG-GAL-035-retire-cold-masters-from-gallery-lfs.md).

## Acceptance
1. [x] `tools/verify.py offline` enforces `transport/lfs-policy.json` (`*.zip`, `>= 15 MiB`, and stale-exemption checks) with negative unit tests, `tools/cleanup_local.py` passes unit tests, and `docs/ultrasound/` links pass offline verification.
2. [x] Every new R2 Object Library archive pinned in `transport/collection-archives.json` is cleared for public access, passes full-byte readback, and restores cleanly into a fresh directory via `transport/tools/restore_collection.py`.
3. [x] Every retired path was audited with `uv run python tools/verify.py retained <path>` and checked for additional study and Gallery readers. All retired files fall below the exemption threshold. The remaining exemptions record the named uses.
4. [x] All repository gates (`uv run pytest src/assetkit/tests -q`, `uv run assetkit validate`, `uv run assetkit review check`, `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`) pass after Slice 34B.
5. [x] Local cleanup (Slice 34C) ran after the verified merge and fresh remote recovery. Active receipts and recovery bundles are retained.
