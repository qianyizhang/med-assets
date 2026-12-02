---
description: Build a reusable two-phase R2 Object Library collection backup CLI with dual-format dry-run plans (JSON + Markdown) and hash-pinned apply after review.
scope: storage governance and R2 backup tooling
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-009
work_status: done
work_kind: build
added: 2026-12-02
tags: repository, transport
depends_on: RGC-008
---

# RGC-009 · Reusable R2 Object Library backup scaffold (dry-run & apply)

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`transport/tools/restore_collection.py` restores pinned collection ZIPs from [transport/collection-archives.json](../../../transport/collection-archives.json), but no reusable command plans, audits, packs, uploads, and verifies new R2 Object Library collection archives. Phase B (`RGC-003`, `RGC-004`, `RGC-005`) uses this tool for groups selected for cold recovery under the [retention decisions](../../campaigns/repository-compaction.md#retention-decisions). Each upload requires review of its dry-run report under the [campaign authorization](../../campaigns/repository-compaction.md#execution-authorization).

Build one deterministic, test-covered CLI at `transport/tools/archive_collection.py` (sibling to [restore_collection.py](../../../transport/tools/restore_collection.py)) that makes every R2 Object Library backup reproducible, auditable in both agent-friendly JSON and human-readable Markdown, and strictly hash-pinned between review and execution.

## Scope

1. **Subcommand 1 · `plan` (read-only `--dry-run`; zero network writes, zero Git edits):**
   - Inputs: `--collection <id>`, explicit path list or JSON/text manifest (`--paths-file`), `--rights-evidence <path-or-note>`, `--max-zip-mib` (default `32`, matching existing `ultrasound-gallery-discovery-01..05` chunk sizing), and `--out-dir` (default `.artifacts/r2-backup-plans/<collection>/`).
   - Pre-flight audits (fail fast on any violation):
     - Confirm every input path is a regular tracked file inside the repo (no symlinks, no path traversal, no missing/unhydrated LFS pointers).
     - Refuse restricted/`localOnly`/private paths and refuse paths listed in immutable [sources/imports/SHA256SUMS](../../../sources/imports/SHA256SUMS) in every campaign plan.
     - Invoke `tools/verify.py retained` logic across all selected paths and embed the exact reader/consumer report in the dry-run output (surfacing active readers, Gallery/AssetKit bindings, and teaching/review references so reviewers see what must migrate before retirement).
     - Compute exact SHA-256 and byte counts for every member, partition deterministically into one or more `<= max-zip-mib` ZIP chunks (`<collection>.zip` or `<collection>-01.zip`, `-02.zip`, ...), generate canonical `members.json` (matching `restore_collection.py` expectations), and compute each deterministic ZIP's exact `bytes`, `sha256`, and Object Library key (`library/med-assets/collections/<sha256>--<file>`).
   - Dual-format output under `.artifacts/r2-backup-plans/<collection>/`:
     - **`plan.json` (agent-friendly):** schema-versioned plan containing `baseCommit`, `collection`, `planSha256`, rights attestation, per-member `{path, bytes, sha256, lfs, retainedReaders}`, chunk definitions, proposed `transport/collection-archives.json` entries, and byte/file-count totals.
     - **`plan.md` (human-readable):** concise review brief with totals (files, LFS vs plain-Git bytes, chunk count/sizes), rights & exclusion summary, active-reader table (highlighting any non-empty readers), sample/grouped paths, and the exact `apply` command pinned to `planSha256`.
2. **Subcommand 2 · `apply --plan <plan.json> --plan-sha256 <sha256>` (reviewed):**
   - Recheck import exclusions, verify `planSha256` against `plan.json` and re-hash every selected working-tree file before touching the network; abort immediately on any mismatch or drift.
   - Build deterministic ZIP chunk(s) into `.artifacts/r2-backup-plans/<collection>/zips/` and assert exact byte count and SHA-256 match `plan.json`.
   - Read `OBJECT_LIBRARY_UPLOAD_PASSWORD` from `.env.local` or the environment (never logging or placing credentials in argv/stdout/Git). Probe/skip already-present matching keys; upload missing ZIP chunk(s) via `x-upload-password`, omitting `Origin`, disabling redirects, honoring provider rate windows and `Retry-After`, and distinguishing `403` auth errors from edge blocks.
   - Verify every uploaded chunk via anonymous HTTP readback (length + SHA-256) and run `transport/tools/restore_collection.py` into a fresh temporary directory to prove full member-by-member recovery.
   - Atomically update [transport/collection-archives.json](../../../transport/collection-archives.json) and write an apply receipt (`apply-receipt.json` + `apply-receipt.md`) into `.artifacts/r2-backup-plans/<collection>/`.
   - **Never delete tracked Git/LFS files inside `apply`:** path retirement stays a separate, audited step after `collection-archives.json` and migrated readers are verified.
3. **Documentation and tests:**
   - Document `archive_collection.py` (`plan` → review and authorization → `apply`) in [transport/README.md](../../../transport/README.md#artifact-backups).
   - Add unit and integration tests under `tests/` (with mocked HTTP server / offline fixture) covering: deterministic ZIP/plan hashing, chunk splitting at `--max-zip-mib`, rejection of restricted/`localOnly`/unhydrated/import-protected paths, drift detection in `apply`, skip-existing idempotency, `403`/redirect refusal, and round-trip fresh restore via `restore_collection.py`.

## Acceptance

- [x] `uv run python transport/tools/archive_collection.py plan ...` runs read-only with zero network/Git writes and emits both valid `plan.json` and concise `plan.md` with exact `planSha256`, `retained` reader summary, and `<= 32 MiB` chunk definitions.
- [x] `apply` refuses mismatched `--plan-sha256`, drifted source files, redirects, or failed readback/fresh-restore; leaves Git tracked payloads untouched; and passes mocked upload/readback/idempotency/restore tests.
- [x] Round-trip ZIP produced by `archive_collection.py` restores cleanly through existing [transport/tools/restore_collection.py](../../../transport/tools/restore_collection.py) without modifying the restore contract.
- [x] [transport/README.md](../../../transport/README.md) documents the dry-run review workflow; `uv run python tools/verify.py offline`, `uv run pytest src/assetkit/tests -q`, new transport tests, and `uv run pre-commit run` pass.

## Local delivery

Independent Astra High review returned **Go** on staged patch `714984aa` over `dd0b0705`. Read-only planning exercises the real retention scanner and binds the current Git revision, member identities, rights controls, proposed catalog and exact ZIP bytes. The tool rejected known restricted paths and digest aliases, and the large-member test compressed a 37.5 MB source into a 16.1 MB ZIP within the single-request limit.

Fake Object Library tests exercised upload, provider delays, anonymous readback, fresh restore, catalog update and recovery after an interrupted apply. An existing Object Library archive downloaded anonymously with matching size and SHA-256. No new objects were uploaded for this slice. The Development organs review record is a rights controller and must retain its bindings through later migrations.

[Independent review](../../../.artifacts/repository-compaction/RGC-009/independent/README.md) · [Builder checks](../../../.artifacts/repository-compaction/RGC-009/builder/README.md) · [Final staged gates](../../../.artifacts/repository-compaction/RGC-009/closeout-gates/receipt.json)
