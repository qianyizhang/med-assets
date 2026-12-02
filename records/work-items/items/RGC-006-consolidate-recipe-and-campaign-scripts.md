---
description: Relocate maintained scripts and retire obsolete scripts under records/, prune superseded recipe scripts whose exports were archived in RGC-005, and extract bounded shared parameterized runners under src/med_assets/ and tools/.
scope: repository compaction and maintainability
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-006
work_status: done
work_kind: build
added: 2026-12-01
tags: repository
depends_on: RGC-001, RGC-005, RGC-008
---

# RGC-006 · Consolidate per-asset recipe and campaign scripts

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Of the repository's tracked Python files, `38` live inside `records/campaigns/` (`37` Wave 1–2B and Wave 4 ultrasound scripts + `1` active teaching-coverage script) and hundreds are per-revision boilerplate scripts under `models/`. Drive `records/` to zero Python files, prune superseded recipe scripts whose exports were archived in [RGC-005](RGC-005-unchain-and-prune-superseded-lfs-glbs.md), and extract a small set of proven shared parameterized runners under `src/med_assets/` and `tools/` for future revisions — without gratuitously rewriting frozen working legacy recipes.

## Scope

1. **Zero `.py` files under `records/` (`38` files at `main@23465228`):**
   - Migrate the coverage command to [tools/teaching_review_coverage.py](../../../tools/teaching_review_coverage.py) and update all callers and `tests/test_teaching_review_coverage.py`.
   - Audit the 37 Wave 1–2B and Wave 4 scripts. Move any script needed for a named use to its maintained owner. For obsolete scripts and superseded recipes, obtain the grouped disposal Go under the [campaign retention decisions](../../campaigns/repository-compaction.md#retention-decisions) and update their readers. Git history identifies the retired script revision.
   - Remove all `legacyRecordsPython` exemptions from [transport/repo-hygiene.json](../../../transport/repo-hygiene.json) so `legacyRecordsPython` reaches **`0`**.
2. **Bounded model/review recipe consolidation:**
   - Retire superseded `r01..rN-1` recipe scripts whose exports were archived under [RGC-005](RGC-005-unchain-and-prune-superseded-lfs-glbs.md) after verifying `tools/verify_recipe_dependencies.py` and active `asset.record.json` references.
   - Extract up to **3 shared parameterized runners** under `src/med_assets/` + `tools/` covering the highest-duplication flows (building on existing `tools/rebuild_asset.py` and `tools/rebuild_mesh.py`):
     1. clay-plate / matched-view rendering,
     2. GLB / mesh QA checks, and
     3. standard decimation / rebuild export.
   - Migrate **2–3 representative active model packages** onto the shared runners with exact output/tolerance replay proof, and document the declarative runner pattern in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md#maintaining-an-asset) for future revisions.
   - **Out of scope:** rewriting working frozen legacy Blender recipes outside the 2–3 pilot packages.

## Acceptance

- [x] Zero `.py` files remain under `records/`; `tools/teaching_review_coverage.py` runs from its new owner with passing tests; `legacyRecordsPython` in `transport/repo-hygiene.json` is `0`.
- [x] Superseded `r01..rN-1` recipe scripts for `RGC-005`-archived exports are cleanly retired with zero broken recipe dependency links.
- [x] Up to 3 shared parameterized runners live under `src/med_assets/` + `tools/`, are documented in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md#maintaining-an-asset), and pass exact replay verification on 2–3 migrated representative active model packages (plus unit/negative tests).
- [x] `tools/verify_recipe_dependencies.py`, `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

- Removed all 38 Python files under `records/`. Moved or consolidated 12 maintained inputs into 11 destinations, including teaching coverage, the shared measurement interface, and the current pancreas and thyroid review commands. Retired 26 historical scripts in 11 independently approved groups. The revised replay guides pin the original script tree to `15a6c428` and list the original source inputs separately.
- Retired all 38 `legacyRecordsPython` exemptions. All 591 import-ledger paths and 76 current Wave 5 review-package hashes are unchanged. The seven historical models moved in RGC-005 still have metadata-only replay definitions and approved patches. The active shared patcher and those declarations remain available for historical replay.
- Added one shared maternal mesh runner with small owner entry points and exact input and output ledgers. Ordinary replay of the early gestational rim and first-trimester maternal bladder reproduced the tracking files byte for byte. Both have 9,950 triangles. Verified fresh output and occupied-output rejection. The staged owner pins and the dependent limited-pregnancy reference bind the new recipe bytes.
- Verified all five choroid and fetal-detail meshes in the pinned Blender environment. The fetal-detail comparison retains the original historical assembler and Wave 1B pins. The active rebuild consumes the exact shared topology source and rejects changed inputs.
- Confirmed the relocated coverage command can check the tracked scorecard and independently run the historical audit against `a6f4b3c`. The current Workflow describes the owner-ledger and shared-runner pattern.

### Verification

The recipe graph verified 146 inputs and the closed Wave 5 metadata check verified 215 pins. The offline Gallery candidate retained all 11,718 route identities and the study catalog. The scope-specific checks cover scientific geometry, exact replay and rejected input paths. The original native CT staging was unavailable for a full pancreas and thyroid replay. Scoped pancreas orientation accepted the unchanged case and rejected a 12 mm translation in the synthetic fixture. The thyroid neighbor checker rejected a wrong reference. Historical CT and clay pixel replays require the original staged data.

The independent disposal decision is attached to plan SHA-256 `23b1199765359832cde2b061d26161eb14a5b30e7d2b2a49fcbbfcb167f0469a` and sorted path-list SHA-256 `17c55b50d34e232ccdaee2228591c97427f4d9b2b22d6f6e4947e993bd221c4f`. The exact inventory, normal replay checks and final gates are in `.artifacts/repository-compaction/RGC-006/`.

Astra High returned implementation Go on staged patch `9afbd2dc3fce6dbe6e58e1142f520c492523d64ca8dde09e5f91b002e74e4725` from `ef19cd1a`. Independent offline checks included 288 Python tests and seven Gallery Node suites. The real pinned Gallery passed the Ultrasound Development and Worked browser journeys.
