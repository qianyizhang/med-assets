---
description: Archive closed Wave 1-5A ultrasound development witness images and JSONs to R2 Object Library and verify digests against the archive manifest.
scope: storage governance and LFS compaction
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-003
work_status: ready
work_kind: build
added: 2026-12-01
tags: repository, transport, evidence
depends_on: RGC-001
---

# RGC-003 · Archive ultrasound development witnesses

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

`experiments/ultrasound-sweep/development/` holds `1,214` tracked files (`902 .webp`, `76 .png`, `198 .json`, `18 .jpg`, `46.5 MiB` LFS), accounting for **41% of all LFS files** and **74% of Wave 5's `+400` LFS file growth** because study assembly verifies Development witness digests against live Git paths (noted as a blocker in [AG-GAL-034](AG-GAL-034-compact-lfs-and-repo-hygiene.md)). Decouple closed witness verification from live Git checkout paths and archive closed waves to [R2 Object Library](../../../transport/README.md#artifact-backups).

## Scope

1. **Audit readers and public rights:** Run `uv run python tools/verify.py retained` across `experiments/ultrasound-sweep/development/`, distinguish active Wave 5B/live Gallery consumers from closed Wave 1–5A historical witness sets, and verify redistribution rights for public Object Library archiving.
2. **Pack and pin R2 collection archive(s):** Bundle eligible closed development witness sets into immutable collection ZIP(s) in [transport/collection-archives.json](../../../transport/collection-archives.json) with full member checksums, original paths, and attribution; verify anonymous readback and fresh restore via `transport/tools/restore_collection.py`.
3. **Migrate digest verification:** Update ultrasound study assembly and offline verifiers so closed development witnesses are verified against their pinned archive/checksum manifest rather than requiring ~978 live LFS images in every checkout. Retain compact summary ledgers and active Gallery-served media in place.

## Acceptance

- [ ] Every archived collection ZIP passes full-byte anonymous R2 readback and clean member-by-member restore into a fresh directory.
- [ ] Study assembly, Gallery offline build, and ultrasound verification pass with archived witness paths absent from the working tree.
- [ ] Target reduction: retire `>= 850` closed development LFS image paths (`>= 38 MiB`) and associated raw witness JSONs from `HEAD`, updating `RGC-001` exemptions downward.
- [ ] `uv run python tools/verify.py offline` and `uv run python tools/verify.py payload-integrity` pass; upload and deletion steps receive explicit authorization.
