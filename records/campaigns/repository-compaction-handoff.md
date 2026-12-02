---
description: Orchestrator runbook for the Repository Compaction & Governance campaign delegating build/fix slices to sol-high and independent read-only review to astra-high.
scope: multi-agent orchestration handoff
status: stable
last_update: 2026-12-02
document_class: coordination
---

# Orchestrator handoff · Repository compaction & governance

Own local execution of Phases A–C on branch **`refactor/repository-compaction`** (branched from `main@23465228`). Delegate implementation and fixes to **`sol-high`** and independent read-only verification to **`astra-high`**. Read [repository-compaction.md](repository-compaction.md) for the live baseline, settled decisions, and current phase status; each work item (`RGC-008`, `RGC-002`, `RGC-009`, `RGC-003`, `RGC-004`, `RGC-005`, `RGC-006`) owns its own scope and acceptance checklist. [RGC-007](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) is explicitly deferred outside this branch.

## Role contract

| Role | Owns | Authority boundaries |
| --- | --- | --- |
| **Orchestrator** | Branch hygiene (`refactor/repository-compaction`), slice dispatch, R2 dry-run human review packets, campaign/RGC status updates, and the agreed planning commit before dispatch, and scoped implementation commits after `astra-high` returns `Go`. | Records independent Go for each disposal list and upload plan under the [campaign authorization](repository-compaction.md#execution-authorization). Never pushes, writes Gallery Site R2, rewrites history, or merges to `main`. |
| **`sol-high`** *(builder / fixer)* | Implements one bounded slice (or disjoint file set) at a time in the working tree, runs slice + repo checks, and fixes `astra-high` findings (max 2 review–fix cycles per slice). | Writes code/docs/tests and `.artifacts/` dry-run outputs only. Never runs `git commit`, `git push`, `archive_collection.py apply`, or branch operations. |
| **`astra-high`** *(independent judge)* | Strictly read-only review of the live working tree, `git diff`, test outputs, negative/failure paths, `tools/verify.py retained`, public-rights checks, and R2 dry-run plans. | Never edits files and never trusts builder prose without inspecting files/commands directly. Emits a structured **`Go`**, **`Conditional`**, or **`No-Go`** verdict with exact evidence. |

## First dispatch & resume

1. Confirm checkout state:
   ```sh
   git status --short --branch
   git log -5 --oneline
   ```
   Stay on `refactor/repository-compaction`. Preserve the rollback commits `23465228` (main baseline) and `bc7685d4` (Wave 5), and any unrelated edits.
2. Read [repository-compaction.md](repository-compaction.md) and resume at the first unfinished slice in the A–C table below, after the preceding slice and phase checks. RGC-008 starts Phase A. RGC-007 belongs to a separate campaign.
3. Follow [docs/WORKFLOW.md](../../docs/WORKFLOW.md) and [transport/README.md](../../transport/README.md) for repository gates, retention checks, and `.env.local` credential hygiene (`OBJECT_LIBRARY_UPLOAD_PASSWORD` is read only by `archive_collection.py apply` after independent pre-upload Go; never print or log credentials).

## Execution sequence

Execute in phase order after independent Go and local commits. The [campaign authorization](repository-compaction.md#execution-authorization) records the Phase A Go and places human review at campaign closeout.

| Phase | Ordered slices | Spec | Gate before continuing |
| --- | --- | --- | --- |
| **Phase A** *(zero uploads)* | 1. `RGC-008` (`lib/med_assets` → `src/med_assets` + `src/med_assets/ultrasound/`, retire `lib/`, re-seal Worked receipt against `23465228`)<br>2. `RGC-002` (11 Wave 5B `visit.json` `v1`→`v2`, re-seal Worked receipt, sorted 1-entry-per-line `.json` ledgers, `WORKFLOW.md` SSoT) | [RGC-008](../work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md)<br>[RGC-002](../work-items/items/RGC-002-compact-visit-and-governance-formats.md) | `astra-high` `Go` per slice + **Lead Go recorded** |
| **Phase B.0** *(zero uploads)* | 3. `RGC-009` (`transport/tools/archive_collection.py` `plan` JSON+MD dry-run & hash-pinned `apply`, mocked offline tests, `transport/README.md`) | [RGC-009](../work-items/items/RGC-009-r2-collection-backup-scaffold.md) | `astra-high` `Go` + local commit before planning Phase B.1–B.3 backups |
| **Phase B.1–B.3** *(reviewed R2 backups)* | 4. `RGC-003` (classify and retire eligible closed Wave 1–5A `experiments/ultrasound-sweep/development/` witnesses & migrate digest checks)<br>5. `RGC-004` (classify closed review stills & non-import JSON dumps, lossless `.webp` active review PNGs, resolve all 83 plain-Git JPEGs → `legacyJpeg: 0`; **preserve every import-ledger path**)<br>6. `RGC-005` (AssetKit external `recovery` pins, classify superseded model GLBs, collapse safe post-`RGC-003`/`004` duplicate LFS OIDs) | [RGC-003](../work-items/items/RGC-003-archive-ultrasound-development-witnesses.md)<br>[RGC-004](../work-items/items/RGC-004-compact-review-stills-and-audit-dumps.md)<br>[RGC-005](../work-items/items/RGC-005-unchain-and-prune-superseded-lfs-glbs.md) | **Independent pre-upload Go** before every `apply` and independent Go per slice |
| **Phase C** *(zero uploads)* | 7. `RGC-006` (zero `.py` under `records/` / `legacyRecordsPython: 0`, prune `RGC-005`-archived revision scripts, <= 3 shared runners under `src/med_assets/` + `tools/` proven on 2–3 active packages) | [RGC-006](../work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md) | `astra-high` `Go` + **Final human review** |

## Standard slice loop (non-upload slices)

Run this exact loop for `RGC-008`, `RGC-002`, `RGC-009`, `RGC-006`, and the code-only sub-slices of `RGC-005`:

1. **Dispatch `sol-high`** with the slice ID, exact spec path, base commit, disjoint write scope, required tests (including negative/failure tests), and explicit prohibition on committing/pushing/uploading.
2. **Dispatch `astra-high`** (read-only) once `sol-high` reports green. Require `astra-high` to inspect actual diffs, re-run the acceptance gates independently, verify negative tests and edge cases, and return `Go`, `Conditional`, or `No-Go`.
3. **Fix loop (max 2 cycles):** On `No-Go` or `Conditional`, return `astra-high`'s exact findings list to `sol-high`, then re-judge with `astra-high`. If a slice still fails after 2 fix cycles — or hits a blocked source/rights/tolerance/contract conflict — mark the slice `blocked` with exact evidence, preserve the working state cleanly, and stop for human direction.
4. **Commit & record (orchestrator only):** On `astra-high` `Go`, update the slice's `RGC-*.md` checkboxes/`work_status: done` and [repository-compaction.md](repository-compaction.md), run the full repo verification gates below, and create one scoped commit on `refactor/repository-compaction`.

## Disposal without a new backup

Use the [campaign retention decisions](repository-compaction.md#retention-decisions) wherever a slice proposes disposal, including Phase C scripts. Before removal, the orchestrator records one list per slice with exact paths grouped by purpose, why each use ended, and the affected readers and links. Check dynamic readers as well as the retained-path report. Obtain independent Go on the listed paths. Record the decision with the slice and verify the affected readers after the change. Archive batches follow the separate protocol below.

## R2 backup dry-run protocol (`RGC-003`, `RGC-004`, `RGC-005`)

Never upload to Object Library or retire backed-up tracked paths in one unreviewed step. Every R2 backup batch follows these five stages:

1. **Plan (`sol-high`, read-only dry-run):** Run `uv run python transport/tools/archive_collection.py plan ...` to generate `.artifacts/r2-backup-plans/<collection>/plan.json` (agent-friendly) and `plan.md` (human-readable), embedding `tools/verify.py retained`, public-rights evidence, `<= 32 MiB` deterministic chunk specs, and `planSha256`.
2. **Pre-upload audit (`astra-high`, read-only):** Independently verify `plan.json` vs `plan.md`, confirm zero `localOnly`/restricted or `sources/imports/SHA256SUMS`-protected paths are selected, inspect every non-empty `retained` reader to confirm the planned reader migration covers it, and emit **`Pre-Upload Go`** or **`No-Go`**.
3. **Record the decision (orchestrator):** Keep a review packet with:
   - path to `plan.md` and `plan.json`,
   - exact `collection` ID, `planSha256`, total file count, LFS/plain-Git bytes, chunk count/sizes,
   - rights attestation & `SHA256SUMS` exclusion confirmation,
   - `retained` reader migration summary, and `astra-high`'s `Pre-Upload Go` verdict,
   - the exact hash-pinned `apply` command. Include the packet in final human review.
4. **Hash-pinned apply + reader migration + retirement:** After independent Go on the exact hash, run `uv run python transport/tools/archive_collection.py apply --plan <plan.json> --plan-sha256 <sha256>` (verifying anonymous HTTP readback, fresh-directory `restore_collection.py` restore, and updated `transport/collection-archives.json`). Then have `sol-high` complete reader migration, retire the verified paths from `HEAD`, ratchet down `transport/repo-hygiene.json` / `transport/lfs-policy.json` exemptions, and run all verification gates.
5. **Final slice judge (`astra-high`, read-only) → commit:** `astra-high` verifies the apply receipt, fresh restore evidence, migrated readers (including negative digest-mismatch tests), exemption ratchets, and repo gates. On `astra-high` `Go`, the orchestrator commits the slice locally.

## Mandatory verification gates

Run and record exact exit status + tested commit for every slice before committing:

```sh
uv run python tools/verify.py offline
uv run python tools/verify.py payload-integrity
uv run pytest src/assetkit/tests -q
uv run assetkit validate
uv run assetkit review check
uv run pre-commit run --all-files
```

Slice-specific gates from each `RGC-*.md` (such as `RGC-008`'s three independent runtime checks, `RGC-002`/`RGC-008`'s Worked receipt bit-identical route/member-hash comparison against `main@23465228`, `RGC-009`'s mocked upload/restore suite, `RGC-004`'s lossless-WebP pixel check, and `RGC-006`'s `tools/verify_recipe_dependencies.py` + 2–3 package replay checks) are mandatory in addition to the shared gates above.

## Delegation brief templates

### `sol-high` builder brief

```markdown
Role: sol-high (builder/fixer) on branch refactor/repository-compaction
Slice: <RGC-XXX> (<short title>)
Base commit: <sha>
Spec (authoritative): records/work-items/items/<RGC-XXX-...>.md
Campaign decisions: records/campaigns/repository-compaction.md

Own:
- Implement all scoped deliverables and negative/failure tests listed in the spec.
- Keep edits strictly within <disjoint paths / slice scope>.
- Run the slice-specific checks and mandatory repository gates.

Hard rules:
- Do NOT run git commit, git push, git merge, or archive_collection.py apply.
- For Phase B backups, run ONLY `archive_collection.py plan` (read-only dry-run) and send the result to the orchestrator. Only the orchestrator runs an approved upload.
- Never modify sources/imports/SHA256SUMS-pinned files.
- Never print or log .env.local secrets.

Deliver:
- Exact changed file list, commands run with raw pass/fail results, metric deltas (files/LOC/LFS MiB/exemptions), and any open risks or limits.
```

### `astra-high` judge brief

```markdown
Role: astra-high (independent read-only judge) on branch refactor/repository-compaction
Slice: <RGC-XXX> (<short title>)
Base commit: <sha>
Spec (authoritative): records/work-items/items/<RGC-XXX-...>.md
Review mode: <Pre-Upload Dry-Run Audit | Final Slice Acceptance>

Own (strictly read-only — modify zero files):
- Inspect git status, git diff, and actual modified/created files directly; treat builder claims as unverified until checked.
- Independently run the slice acceptance checks, negative/failure tests, and repository gates.
- For Pre-Upload Dry-Run Audits: verify plan.json vs plan.md, planSha256, public-rights eligibility, zero SHA256SUMS/localOnly inclusion, and tools/verify.py retained reader coverage.
- Check for silent regressions, unratcheted exemptions, or missing edge-case coverage.

Deliver:
- Verdict: GO | CONDITIONAL | NO-GO (or PRE-UPLOAD GO | NO-GO)
- Checklist mapping every spec acceptance criterion to observed command/file evidence
- Numbered findings (severity, exact file:line or command output, required fix) if not GO
- Residual limits or unrun checks
```

## Campaign closeout packet

Keep evidence at each phase boundary. At closeout deliver one packet containing:
1. **Tested commit SHA** on `refactor/repository-compaction` and list of committed slices.
2. **Metric delta table** vs `main@23465228` (tracked paths removed, net unique LFS bytes saved in a fresh checkout, reasons for retained groups, `repo-hygiene.json` exemption counts, `visit.json` & ledger LOC, `records/` `.py` count).
3. **`astra-high` verdict index** (one line per slice + any open holds/limits).
4. **Gate output summary** (`offline`, `payload-integrity`, `assetkit`, `pre-commit`, plus slice-specific proofs).
5. **Human review request** for the completed local campaign. Obtain separate authorization for publication or integration.
