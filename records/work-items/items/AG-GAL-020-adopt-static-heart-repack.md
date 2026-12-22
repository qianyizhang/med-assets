---
description: Adopt the verified static heart repack as the recommended local Gallery download.
scope: backlog item
status: stable
last_update: 2026-12-22
document_class: work_record
work_id: AG-GAL-020
work_status: done
work_kind: build
added: 2026-11-21
tags: heart, repository
depends_on: AG-GAL-019
residual_of: AG-GAL-019
residual_items: none
---

# AG-GAL-020 — Adopt the static heart repack

**Cardiac opaque exteriors** opens the recommended static r02 revision in the ordinary loopback Gallery. The [r02 package](../../../heart/exterior-presentation/r02/README.md) keeps the 3,408,256-byte export in local Git LFS and documents reconstruction from the pinned r01 control. The [replay recipe](../../../heart/exterior-presentation/README.md#reproduce-and-check) now generates the two r01 intermediates outside Gallery. The compatibility checks below describe the original adoption build.

## Local verification

| Check | Result |
| --- | --- |
| Replay and retained evidence | Rebuilt the exact r02 export on the `e8d4fbf` baseline. The package, local delivery declaration and LFS object bind to SHA-256 `221c8be48c44f49ebbc4a52b2ce4094a5c4b15ea1be01db39038ac8a8f4a52b5`. Rechecked the [AG-GAL-019](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/AG-GAL-019-repack-static-heart-exterior.md) recipe, clean reimport, individual selection receipt and both matched view bindings. The decoded scene and both pixel comparisons agree with the committed receipt. |
| Ordinary Gallery | Chrome found r02 by the family name, opened the exact record and rendered the GLB. It exposed the same 124 named structures as the Blender receipt and isolated the aorta in the viewport. The browser download matched the r02 hash and byte count. The direct record and the shared selected view reopened on reload. |
| Compatibility | The original r01 bookmark and asset URL returned `595380d0aff153db4494fc5f9e8ffba062d0732c2bf0886242ebe1a188d3806f` at 8,951,936 bytes. Checked the repository-source animation link identity and the fitted animation’s unavailable state. The public manifest excludes r02. |
| Recovery | A disposable preview returned 503 for a missing GLB and for same-size corrupt bytes. It served the exact copy at the same URL after restoration. The Gallery viewer surfaced a failed fetch and recovered on **Retry 3D**. |
| Gates | The protected framework check, Gallery build, 16 Gallery and preview tests, broad Chrome Gallery regression, 102-route Library census with 20 exact responses, offline verifier and hydrated payload-integrity verifier passed. |

The Gallery was assembled from the pinned framework with the existing dependency installation. The integrated build includes the assessment follow-up at `29c0215`. The browser and local delivery tests are [in the Gallery tools](../../../sites/anatomy-gallery/README.md#recipes-and-checks). Local captures and receipts are under `.artifacts/AG-GAL-020-heart-default/` for the walkthrough. Review them on 2026-12-21.

## Public release

Publication is deferred. Before a public cutover, follow the [Gallery release process](../../../sites/anatomy-gallery/README.md), check existing public bookmarks and download addresses, and record the deployed revision. The local retirement did not alter the public release.
