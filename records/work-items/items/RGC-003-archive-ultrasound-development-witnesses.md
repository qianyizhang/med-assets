---
description: Keep relevant Wave 1–5A witnesses, verify archived evidence and retire obsolete trials.
scope: storage governance and LFS compaction
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-003
work_status: done
work_kind: build
added: 2026-12-01
tags: repository, transport, evidence
depends_on: RGC-001, RGC-009
---

# RGC-003 · Archive ultrasound development witnesses

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

At `main@23465228`, `experiments/ultrasound-sweep/development/` holds `1,199` tracked files (mostly closed Wave 1–5A witness `.webp`/`.png` stills and raw measurement JSONs), accounting for a major share of repository LFS file count because study assembly verifies Development witness digests against live Git paths (noted as a blocker in [AG-GAL-034](AG-GAL-034-compact-lfs-and-repo-hygiene.md)). Decouple closed witness verification from live Git checkout paths using the [campaign retention decisions](../../campaigns/repository-compaction.md#retention-decisions). Study assembly discovers review directories dynamically. Inspect the finding and its Workbench use before choosing which evidence needs to stay available.

## Scope

1. **Audit readers, rights, and dry-run backup plan:**
   - Distinguish active Gallery/Workbench consumers from closed Wave 1–5A historical witness sets under `experiments/ultrasound-sweep/development/` and verify public redistribution rights for Object Library archiving.
   - For groups needing cold recovery, generate the dry-run backup plan (`plan.json` + `plan.md`) via `transport/tools/archive_collection.py plan` (embedding `tools/verify.py retained`, `<= 32 MiB` deterministic ZIP chunks, exact member digests, and rights evidence).
   - `astra-high` independently reviews the exact dry-run `plan.md` and `planSha256` and the reader migration under the campaign authorization.
2. **Execute hash-pinned R2 archival (`apply`):**
   - After independent Go on the authorized dry-run plan, run `transport/tools/archive_collection.py apply --plan ... --plan-sha256 ...` to upload missing chunk(s), verify anonymous R2 readback and fresh-directory restore via `transport/tools/restore_collection.py`, and update [transport/collection-archives.json](../../../transport/collection-archives.json).
3. **Migrate digest verification & retire archived paths:**
   - Update ultrasound study assembly, Workbench evidence readers, and offline verifiers so closed development witnesses are verified against their pinned archive/checksum manifest rather than requiring live LFS images in every checkout. Retain compact summary ledgers and active Gallery-served media in place.
   - For obsolete trials, record independent Go on the exact grouped disposal list, remove stale Workbench links or listings, and exercise the affected views. Retire approved obsolete paths and verified archive members from `HEAD` and ratchet down the corresponding `legacyReviewPng`, `legacyText`, and `legacyJpeg` exemptions in [transport/repo-hygiene.json](../../../transport/repo-hygiene.json).

## Acceptance

- [x] Each disposal group has independent approval under the campaign authorization and its affected readers have been checked. For each new archive batch, its dry-run backup plan (`plan.json` + `plan.md`) passed `astra-high` audit and independent Go before `archive_collection.py apply` ran.
- [x] Every archived collection ZIP chunk passes anonymous R2 readback and clean member-by-member restore into a fresh directory via `transport/tools/restore_collection.py`.
- [x] Study assembly, Gallery offline build, Workbench checks, and ultrasound verification pass with archived witness paths absent from the working tree (including a negative test confirming a mismatched/unpinned archive digest fails).
- [x] Report actual paths retired, net unique LFS bytes saved and reasons for retained groups against the forecast of 850 image paths and 38 MiB. Ratchet down exemptions for the retired paths.
- [x] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

Independently reviewed archive plan `b227fefab2b37649780d375dca8ef7a9384ce3f772239fce772a752e413af954` ran against `15a6c428`. Object Library returned the exact content-addressed ZIP, and anonymous readback and two fresh restores verified its seven rendered trial witnesses. The archive catalog pins the exact extracted member manifest. Metadata checks validate those pins without a download. When building a Study or Workbench view, the preserved routes materialize from a verified local review cache. Changed local or cached bytes and missing or mismatched archive pins fail validation.

Independent disposal Go covered eleven obsolete Wave 3A images in three groups. The retained replacement witnesses still support the axilla, fetal-heart and placenta comparisons. All 18 checked paths were retired, saving 253,978 unique Git LFS bytes. Their WebP paths were outside the exemption maps. The audit accounted for all 1,199 Development paths and kept 1,181 in Git for named active readers, decisions and historical comparisons, including restricted images and groups with unresolved redistribution or retirement evidence. The forecast was higher than the supported retirement set.

Independent review returned **Go** on `3f4f1317`. The shared Study review assembler reproduced every surviving review route with the removed paths absent. The offline Gallery reproduced its entire 11,705-route packed manifest. Canonical Worked playback preserved 9,901 route claims and 2,700 archive member identities. Real Workbench Review, Playback and Assets checks and the Gallery ultrasound suite passed. Loopback verified the seven original archive routes byte for byte and returned 404 for all eleven obsolete paths. Raw CT sweep regeneration was outside this verification because the hydrated authoring staging tree was unavailable. [Independent pre-upload and disposal record](../../../.artifacts/repository-compaction/RGC-003/orchestrator/archive-review.md) · [Apply receipt](../../../.artifacts/r2-backup-plans/ultrasound-development-originals-trials/apply-receipt.json) · [Builder evidence](../../../.artifacts/repository-compaction/RGC-003/builder/README.md) · [Final staged gates](../../../.artifacts/repository-compaction/RGC-003/closeout-gates/receipt.json)
