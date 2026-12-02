---
description: Apply retention decisions to closed review stills, non-import JSON dumps and plain-Git binary outliers. Transcode active review PNGs to lossless WebP and migrate active JPEGs to LFS.
scope: storage governance and repository compaction
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-004
work_status: done
work_kind: build
added: 2026-12-01
tags: repository, transport, evidence
depends_on: RGC-001, RGC-009
---

# RGC-004 · Compact review stills and legacy JSON audit dumps

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`reviews/` is the single largest source of plain-Git LOC and non-GLB LFS bytes (`257` uncompressed `.png` stills in LFS under `reviews/`, `4` oversized plain-Git review `.svg` files led by `reviews/eye_exterior/.../teaching.svg` at `3.4 MB`, and `83` plain-Git `.jpg` files totaling `9.7 MB` across `reviews/`, `experiments/ultrasound-sweep/`, and `lessons/`). Use the [audit-dump retention rule](../../../docs/WORKFLOW.md#retention) and the [campaign retention decisions](../../campaigns/repository-compaction.md#retention-decisions) for closed review media.

**Immutable import-ledger boundary:** Ten `legacyText` files (including `body/anatomy-workshop-r1/docs/{FINAL_EXPORT_VALIDATION,MESH_QA}.json` and `heart/Cardiac_Atlas_Animated/authored_morph_samples.json`) are pinned in immutable [sources/imports/SHA256SUMS](../../../sources/imports/SHA256SUMS). Leave all `SHA256SUMS`-pinned files **untouched in place** to preserve import provenance without adding `current-import-overrides.json` churn.

## Scope

1. **Historical & active review stills (`reviews/`):**
   - Audit LFS stills under `reviews/` (`257` `.png`, `359` `.webp`) with `tools/verify.py retained` and Gallery/teaching readers.
   - For the smallest evidence set needed for a named cold use, plan and (after independent Go on the exact dry-run `plan.md` and `planSha256`) archive closed/superseded review still sets with cleared public rights into pinned R2 Object Library collection ZIP chunk(s) via `transport/tools/archive_collection.py`, keeping summary READMEs and recovery commands in Git.
   - For **active** review plates that must remain tracked in Git LFS, transcode uncompressed `.png` plates to **lossless `.webp`** (preserving exact pixel evidence for anatomical comparison) and update referencing review records and Gallery/teaching pins cleanly.
2. **Legacy non-import raw JSON audit dumps (`>100 KB`):**
   - Audit the non-import raw JSON dumps across `reviews/` and `models/` (such as `frame-results.json`, `frozen.json`, `normal-only-derivation-audit.json`, `render-evidence.json`, `build-receipt.json`, and bulk `measurements.json` dumps), excluding every path listed in `sources/imports/SHA256SUMS`.
   - Where a named use requires the raw dump only for recovery, archive the exact JSON via `archive_collection.py` (independent dry-run approval and hash-pinned `apply`) and replace the tracked file with a compact summary ledger + SHA-256 and byte count per [WORKFLOW.md](../../../docs/WORKFLOW.md#retention).
3. **Plain-Git binary outliers (`4` review `.svg` + `83` plain-Git `.jpg`):**
   - Apply the retention decisions to the `4` oversized plain-Git review SVGs (`reviews/eye_exterior/2026-10-30-z-native-courses-r01/presentation/teaching.svg` and the `3` `reviews/spinal_cord/.../comparison-*.svg` files), preserving active diagram SVGs under `body/2d-v4/` and `diagrams/`.
   - Audit all remaining plain-Git `.jpg` files (`83` at baseline, `0` in `SHA256SUMS`): dispose of approved obsolete groups, archive JPEGs with named cold uses, and migrate remaining **active** JPEGs (`lessons/`, active `reviews/teaching-assessments/`) into **Git LFS** so `legacyJpeg` in [transport/repo-hygiene.json](../../../transport/repo-hygiene.json) reaches **`0`**.

## Acceptance

The [campaign authorization](../../campaigns/repository-compaction.md#execution-authorization) places human review at campaign closeout.

- [x] Every R2 archive batch passed `archive_collection.py plan` (`plan.json` + `plan.md`), independent Go on the exact plan, hash-pinned `apply`, anonymous R2 readback, and fresh `restore_collection.py` restore before removal.
- [x] Every path listed in `sources/imports/SHA256SUMS` is preserved in place and verified under the existing import policy. Check that all obsolete stills and dumps removed had a grouped disposal Go and their readers were reconciled. Verify that active teaching claims, Gallery routes, and lossless-WebP pixel equality checks pass.
- [x] `legacyJpeg` in `transport/repo-hygiene.json` is reduced to `0`; `legacyReviewPng`, `legacySvg`, and `legacyText` exemptions are ratcheted down for every archived/transcoded/compacted path.
- [x] Compare actual results with the forecast of 120–160 MiB saved and 250 stills handled. Report paths retired or transcoded, net unique LFS bytes saved, non-import JSON LOC reduction and reasons for retained groups.
- [x] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

- Replaced 64 tracked PNG masters with their existing lossless WebP displays. Exact decoded pixels and dimensions match. The original PNGs remain recoverable through Gallery and its sealed release archive. The standalone arch lesson uses the tracked displays. Signed Achilles, marrow, arch and UFF readers recover the historical bytes and refuse incorrect recovery.
- Moved 83 JPEGs and four SVGs into LFS at the same paths. Their bytes, original addresses and attribution were verified. The four scopes in the hygiene ledger changed from `legacyJpeg 83 → 0`, `legacySvg 9 → 5`, `legacyReviewPng 333 → 269` and `legacyText 41 → 40`.
- Archived the single 874,844-byte sanitized heart and lymph frame-results JSON as `rgc004-heart-lymph-frame-results`. Independent pre-upload Go was bound to plan SHA-256 `c2fad163655df18f63333b2e8b29cca82d051ad97b3c421605fcee3be8afc601`. Anonymous readback and a separate fresh restore reproduced the declared member SHA-256. The 23,439-byte tracked summary retains all 14 capture states, comparisons and aggregate results. This removes 31,651 raw ledger lines and retains the original scope, manifest and provenance. The separate original CI ZIP stays local.
- The 64 original PNGs totaled 41,346,544 bytes. Replacement displays total 18,171,250 bytes. Migration of exact JPEGs and SVGs adds 14,328,991 bytes to LFS, for a net reduction of 8,846,303 unique LFS checkout bytes. There are 65 removals and 76 additions relative to the slice base, including the replacements, recovery tool and ten original published Markdown resources. All 591 protected imports are unchanged.
- Audited all 257 PNGs. The other 193 have per-path dispositions. Retained groups cover a 16-bit source, five native grayscale sources, 33 non-indexed or signed evidence inputs, 44 original capture or render inputs, seven active reader migrations, and 103 case-specific display candidates requiring selection and a new delivery decision. The FDI31 raw audit stays with its current local-only provenance until its release status is established. The actual reduction is below the 120–160 MiB forecast.

### Verification

The ordinary offline Gallery candidate assembled with the 64 original source paths absent and the exact original bytes restored from the sealed Gallery recovery. All 11,705 prior route identities and the study catalog match the baseline. This includes the ten historical README addresses. The candidate adds 13 review evidence addresses. Direct anonymous checks verified the 224 indexed original PNGs and the four selected Review Evidence aliases. The exact approval packet, inventory, image hashes, route comparison, archive restoration and six-gate receipt are in `.artifacts/repository-compaction/RGC-004/`. Gallery publication stays outside this branch.

The pinned Chrome for Testing build passed Library, Compare, refinements, teaching targets, collections and ultrasound playback. Ovary timed out in the combined run and passed on separate candidate and unchanged baseline runs. The standalone arch browser check passed both languages, 28 landmarks and missing-image retry. The independent implementation Go reviewed the staged patch at `827c1a76`, including the updated hygiene test for migrated JPEGs, 286 offline Python regressions and all indexed LFS identities.
