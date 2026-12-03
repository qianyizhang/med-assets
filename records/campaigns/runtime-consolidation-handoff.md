---
description: Verified local delivery of the five ADR 0002 runtime and lesson ownership slices.
scope: ultrasound Python and browser runtime, authored visits, and Body Systems export and recovery
status: stable
last_update: 2026-12-03
document_class: coordination
---

# ADR 0002 · Runtime consolidation

Gallery and Workbench use installed Python modules and a shared static browser package. The Ultrasound Anatomy lesson owns all 32 authored visits. The Body Systems lesson owns its renderer, display exporter and teaching-media checksum list. The five slices below passed independent review and were committed locally on `codex/ultrasound-runtime-python`. [Architecture decision](../../docs/adr/0002-promote-runtime-code-into-deep-modules.md)

## Delivery

| Slice | Local commit and verdict | Checks that established acceptance |
| --- | --- | --- |
| 1 · Python verification | `24422beb` · Go | Gallery and Workbench reject altered standalone digests, namespaces and directory aliases. The dependency-light verifier ran from a wheel outside the checkout. The AssetKit reader checked valid v1/v2 variants and rejected missing source IDs. [Review and gates](../../.artifacts/runtime-consolidation/slice-1/review.md) |
| 2 · Repository-side orchestration | `6f85d143` · Go | Installed Gallery and Workbench code resolved 32 visits with experiment Python imports blocked. All 43 Workbench donor meshes and their inventory matched. An invalid release preserved the previous build. [Review and gates](../../.artifacts/runtime-consolidation/slice-2/review.md) |
| 3 · Body Systems | `8c11cd6c` · Go | The relocated renderer and exporter reconstructed 132 exact WebPs for 70 plate uses across eleven systems. Restore verified all 327 teaching archive files. The ordinary Gallery built with reads of the render and restore directories denied. [Review and gates](../../.artifacts/runtime-consolidation/slice-3/review.md) |
| 4 · Authored visits | `99df08d8` · Go | The flat lesson layout preserves 32 declaration identities and all 64 moved producer inputs. Flat and formerly wave-nested visits played through their issued URLs. A missing shared carotid helper exercised the acquisition fallback. [Review and gates](../../.artifacts/runtime-consolidation/slice-4/review.md) |
| 5 · Shared browser package | `565e7d7d` · Go | All 33 static browser sources matched issued file bytes. Node 24 package tests, both host browsers, direct staging and missing-module checks passed. The Worked receipt covers 233 producer inputs. [Review and gates](../../.artifacts/runtime-consolidation/slice-5/review.md) |

The builder and independent reviewer used Python 3.12 and Node 24. Each slice passed the offline verifier, hydrated payload-integrity check, AssetKit tests, registry validation, teaching review check, pre-commit and focused Worked scaffold/compact tests. Gate receipts bind each result to the patch that was committed. [Repository gates](../../docs/WORKFLOW.md#verification) · [Commit-to-evidence audit](../../.artifacts/runtime-consolidation/closeout-audit.json)

## Release identity and rollback

- **Full Gallery.** Every slice reproduced manifest SHA-256 `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09`. The lead approved this baseline after the installed-tooling commit `139ef4d6` changed twelve published README evidence routes. All 9,901 ultrasound routes matched the previous seal. [Baseline comparison](../../.artifacts/runtime-consolidation/baseline-drift.json)
- **Worked playback.** Fresh freezes and restores preserved the catalog SHA-256 `b61e6487af581861734e10b14bfa062a4a471895447f46ed5a843022dd8424b4`, all 9,901 route claims, three archive byte identities and all 2,700 named archive members against `5c7ebaca`. The [live receipt](../../experiments/ultrasound-sweep/gallery-worked/receipt.json) and [combined closeout inputs](ultrasound-refinement/wave-5-closeout.json) identify current producers. The historical Wave 5B receipt, catalog and both ZIPs reproduced from the producer at `23465228`. [Historical replay](../../.artifacts/runtime-consolidation/historical.log)
- **Rollback.** The campaign started at `01390536` after the agreed handoff. Each preceding slice commit is a local recovery point. The branch preserves the separate local release and transport authorization required for integration or publication.

## Retained evidence and limits

- **Body Systems.** Blender embeds dates and timings in PNGs. The November PNG bytes and original Workshop receipts were unavailable. The lead requested a fresh reconstruction. All 21 mesh inputs matched, including the two rebuilt s1233 assemblies. Camera, geometry and ordered frame checks qualified the fresh receipts. Every issued WebP, the display index and reviewed stops matched byte for byte. The lesson retains the historical pins and strict verification path. [Fresh reconstruction](../../.artifacts/runtime-consolidation/body-systems-baseline/results.json) · [Lesson replay](../../lessons/body-systems/README.md)
- **Archive recovery.** The checksum list moved with its original 40,611 bytes and SHA-256 `97932c7798ec234ae83d00f63d23a05b52f44057ceac369b43dc019f44245068`. The new locator rejected missing or altered checksums and conflicting output. Five package READMEs preserve historical survey links as hash-pinned evidence. [Recovery locator](../../transport/collection-archives.json) · [Affected documentation](../../.artifacts/runtime-consolidation/slice-3/documentation.md)
- **Frozen consumers.** The frozen geometry stages read four original files, `index.html`, `study.css`, `study.js` and `scene.js`. They remain regular files for the pinned build scripts and backup contract. The package supplies the live serving copies. Both areola and all four fetal-detail mesh exports reproduced exactly. Case-specific legacy scripts, sealed pack directories and frozen acquisition recipes remain at their recorded owners. The [visit evidence map](../../lessons/ultrasound-anatomy/README.md#worked-visits) resolves historical declaration strings. Additional recipe generalizations were outside the agreed five slices.

[Documentation changes and historical references](../../.artifacts/runtime-consolidation/documentation.md) lists the affected owners by slice.

The agreed scope came from Q1–Q10 of agy session `bb52d111-883d-46a2-919f-fbc0a5d8979e`. The original execution handoff is available in Git at `01390536`.
