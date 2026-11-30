---
description: Retire eligible cold Blender masters and superseded Gallery GLBs from live Git LFS after verifying their recovery and readers.
scope: Gallery transport and exact asset recovery
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-035
work_status: ready
work_kind: build
added: 2026-11-30
tags: gallery, transport, repository
depends_on: AG-GAL-034
---

# AG-GAL-035 — Retire cold masters from Gallery LFS

## Scope

Audit the seven tracked Blender masters, the pre-economy breast and muscle
GLBs, and the FDI31 interface-locked comparison GLB. Keep any exact payload
still required by a maintained recipe or accepted teaching task. Record the
specific reader and its required identity in the decision.

## Acceptance

1. Verify full-byte on-demand recovery from the pinned Gallery index or the
   approved archive catalog before removing a tracked payload.
2. Migrate affected Library, Compare and tooling readers and verify exact
   downloads with the original tracked path absent. Keep the accepted tasks,
   source evidence and supported offline behavior intact.
3. Remove retired entries from the LFS exemptions. Record the paths, bytes,
   retained dependencies and recovery commands. Pass the repository and
   Gallery gates on the follow-up PR.
