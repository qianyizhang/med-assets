---
description: Make ultrasound tours and their reusable model revisions discoverable in the main Anatomy Gallery.
scope: Anatomy Gallery Use Cases and Asset Library
status: stable
last_update: 2026-11-29
document_class: work_record
work_id: AG-GAL-032
work_status: done
work_kind: build
added: 2026-11-25
tags: gallery, ultrasound, evidence, transport
depends_on: none
---

# AG-GAL-032 — Bring ultrasound tours and assets into Gallery discovery

**Owner** · Anatomy Gallery, in coordination with the ultrasound campaign.

A visitor entering through the main Gallery should be able to find a body-region tour, open a named scan view and identify the exact reusable anatomy behind it. Before this slice the Gallery pointed to the original fixed gallbladder lesson. The sweep builder assembled a separate catalog, and the Library carried some upstream models. The refined breast used for probe contact, for example, needs an explicit relationship to its HRA source. [Gallery ultrasound entry](../../../sites/anatomy-gallery/app/src/content/gallery/ultrasound-data.js) · [Sweep catalog builder](../../../experiments/ultrasound-sweep/assemble_tours.py) · [Asset Library contract](../../../docs/gallery/asset-library.md)

## Scope and acceptance

1. Reconcile the assembled sweep catalog against Gallery discovery. Cover abdomen, thyroid, breast and axilla, and the pregnancy stages. Include the normal aortic screening survey from the assembled local study. Record a destination or a specific reason for holding each route or asset family. [Ultrasound campaign](../../campaigns/ultrasound-gallery.md)
2. From **Use Cases → Ultrasound Anatomy**, visitors can open each admitted tour at a named keyframe and return to its collection. Existing gallbladder bookmarks still resolve. Build the links from stable sweep and keyframe identities so a renamed title cannot break discovery.
3. From **Asset Library**, a visitor can find each admitted reusable model and identify which sweeps use its exact revision. Reuse an existing lineage for a refined export and give independently authored anatomy its own source record. Keep probe poses, simulated scans, overlays and acquired comparisons grouped by sweep and keyframe. Review this grouping with the owner before settling the asset display. [Tour and asset review scope](../../../docs/gallery/use-cases/ultrasound-anatomy.md)
4. Preserve the distinction between a modeled scan and an acquired reference. Carry source, credit, reuse terms and export identity into the Gallery. Give restricted or local-only material a visible disposition in the reconciliation. Gallery links must work from the assembled site independently of a developer’s localhost server or ignored build directories. [Acquired reference records](../../../experiments/ultrasound-sweep/research/README.md)
5. Verify the built Gallery from both entry points. Trace a refined breast export and a stage-specific pregnancy model to their keyframes, test the original gallbladder bookmark, and check all catalog links and downloadable identities. Record the tested revision, any held assets and the applicable Gallery and repository gate results. [Verification gates](../../../docs/WORKFLOW.md#verification)

## Accepted local delivery

The [retained catalog](../../../experiments/ultrasound-sweep/gallery-discovery/README.md) brings 28 standalone sweeps and 73 named views into Use Cases. A search in Asset Library finds 41 exact exports across 19 AssetKit owners. The HRA breast family links to its adapted mantle and papilla. The late-pregnancy placenta revision links to presentation, biometry and cord sweeps. The original fixed gallbladder bookmark and its asset-review return remain available.

**Owner approval · 2026-11-29.** The owner approved the grouping delivered in `ea61e0a3`. Asset Library groups reusable models by AssetKit owner and revision and links donors to their adaptations. Each sweep keyframe groups its probe pose, modeled scan, anatomical overlay and acquired comparison.

| Catalog material | Candidate disposition |
| --- | --- |
| Abdominal anatomy, normal aortic screening, thyroid and common carotid | Standalone named views with exact s1233 or s1127 exports. |
| Breast and axilla | Two breast routes and the axillary route. Retained baseline ducts provide context. Both refined duct ports remain held. |
| Pregnancy at four stages | Eleven standalone sweeps. The 32-week anterior placenta uses r04. The separate worked exercise retains its r01 geometry and acquisition. The private age-unspecified fetal study remains local. |
| Acquired comparisons | 60 distributable plates retain their source credit, transformations and license. The 23 noncommercial references retain their citation and terms without their images in this Gallery build. |
| Worked exams and composed tours | The catalog lists all 32 worked visits and both orientation tours individually as study-only. They require their own case sequences, measurements or linked sweep intervals. Adult echo and bilateral carotid duplex retain their separate interactive and cine packages. |
| Reusable anatomy and context | Native scene exports have exact Library readers. Fitted context, baseline duct meshes, probe placement and ungoverned geometry stay with the sweep where they are registered. |

Standalone playback uses the Wave 3A delivery from `747d6e12`; the cleanup baseline is `2967427d`. Public release, remote asset transport and clinical qualification remain separate.

## Verification

The tested `sites/anatomy-gallery` Git tree is `c3d7bce0190530711658719e9bba2b506c607da7` on `asset-governance-v1`. The candidate built with the ordinary offline bootstrap, Node 24, Python 3.12, the frozen npm lock and hydrated LFS files. The built HTML SHA-256 was `f164a97ba684ddb4794d300aac7ff9752d1f5447e17ec967b7515d2b506c76a3`. The digest-bound player route index was `5d89094d3f5128aa8fa4f5e24e9d806dc2b4b0bd5f2006b002e4139402e07918`.

- **Acquisition identity.** The Gallery preserved all 28 pose scripts and 2,900 modeled rasters byte for byte. Its 151 distinct scene meshes matched their digests. The earlier Wave 2B and Wave 3A staging trees agreed on all 1,461 CT mesh, pose and image files. Two carotid staging receipts changed only their model-recipe fingerprint, which includes the breast builder. All 15 earlier CT chapter bindings matched. The worked placenta retained r01 and its companion resolved r04.
- **Portable reads.** The [discovery browser case](../../../sites/anatomy-gallery/tools/verification/ultrasound.mjs) covers both visitor entry points, every named keyframe, a live 3D scene on every sweep, the breast and placenta traces, exact mesh bytes, acquired plate identities, the gallbladder bookmark and return, unknown addresses, and corrupt-mesh recovery. Chrome operated against the built site with external requests blocked and the study server stopped. The broader Library check passed 175 revision or parent routes and 101 exact download responses. It releases each batch of evidence views after an earlier single-tab run exhausted the renderer.
- **Failure and recovery.** The first rendered review exposed missing probe dimensions and geometry. Those shared inputs now ship in the retained gallbladder pack. The browser requires the initialized 3D scene. A corrupt catalog and changed gestational declaration both failed admission. An interrupted freeze left no partial package. A fresh freeze reproduced the retained catalog, per-route packs, acquired still and receipt.
- **Delivery boundary.** Candidate and frozen v10 passed the two-origin release rehearsal, including generated Worker reads, missing objects, API responses and immutable downloads. An inspector-cache eviction in the HTML check prompted verification of the fetched navigation bytes before handing that response to Chrome. Preview integration tests passed. Remote storage availability, deployment and clinical qualification remain outside this local verification.

- **Retained teaching and rights.** The Development browser check decoded all 93 witnesses and downloaded all 23 exact card meshes. Its counter remained at 31 of 410 governed chapters. No held acquired-image digest appeared in the emitted player files.
- **Repository gates.** AssetKit passed 102 tests, native validation, review checks, lint, format and types. The Gallery admission plan reproduced the committed readers. The repository offline gate passed 465 Python tests and four Gallery Node suites. Payload integrity passed for all 1,962 indexed LFS files. The prepared app passed its 18 Node tests and the preview passed all four integration tests.

At owner closeout on 2026-11-29, `uv run assetkit validate` passed with no warnings and `uv run python tools/verify.py offline` passed after [scratch cleanup](../../../docs/ULTRASOUND_REFINEMENT_SPEC.md). All 240 protected audit and source files matched their pre-cleanup hashes.
