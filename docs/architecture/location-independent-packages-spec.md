# Location-independent packages and export resolution

Moving a package changes where a builder finds its files. It must preserve the selected export, bytes, placement and delivery identity. Changing geometry requires a revision and an adoption decision by each consumer. See the [package format](../../src/assetkit/README.md#package-format) for new declarations and the [migration record](#repository-wide-migration) for historical counts and replay.

## Ownership

| Concept | Owner and decision |
| --- | --- |
| Package | The directory an author can move and maintain together. Its declaration names the assets, revisions, exports and inputs it owns. One package can provide several assets. |
| Use | A lesson selects an export and its placement. A reviewer binds an assessment to an export, exact bytes and learner task. Gallery owns the decision to list or serve it. Each keeps its own evidence. |
| Release | The publisher seals public routes, member bytes, playback metadata and recovery information. A deployed player reads the sealed release independently of the authoring checkout. |

A **reference** names an export by asset, revision and export ID. A **pin** identifies bytes by SHA-256 and length. A **locator** tells a reader where those bytes may be obtained. Two assets can share a pin and retain distinct attribution or admission decisions. A package move changes a local locator. An export reference promised to exact consumers keeps its byte identity.

## Core module and interface

Discover declarations once per build. From the repository root, run this example with `uv run python` to resolve the [frozen thyroid visit](../../lessons/ultrasound-anatomy/visits/thyroid-nodule/visit.json) against its [owner](../../models/thyroid_s1127/asset.record.json). It checks the declaration without reading the mesh.

```python
from pathlib import Path

from assetkit.entities import BytePin, ExportRef
from assetkit.registry import AssetRegistry

registry = AssetRegistry.discover(Path.cwd())
thyroid = registry.require_export(
    ExportRef(asset="anatomy:s1127:thyroid", revision="r04", export="thyroid"),
    expected=BytePin(
        sha256="ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5",
        bytes=106232,
    ),
)
print(thyroid.ref.key, thyroid.pin, thyroid.local_path)
```

| Operation | Contract |
| --- | --- |
| [Discover](../../src/assetkit/discovery.py) | Walk the filesystem in deterministic order, excluding fixtures, generated trees and symlinks. Discovery works without Git or Gallery. Rebuild the index after edits. |
| [Resolve](../../src/assetkit/registry.py) | Register owners before binding inputs. Reject duplicates, unresolved dependencies, unsafe paths and invalid pins. `require_export` raises `AssetKitError` for an unknown declared export or conflicting pin. Lookups never build inputs. Recipe planners detect and report cycles. Reviews and uses create no build edges. |
| [Place](../../src/assetkit/entities.py) | Check the effective frame (export override, otherwise revision), voxel grid, part selectors and provenance against the lesson. Preserve missing values. |
| [Read](../../src/med_assets/artifacts.py) | A declared local path may be missing or hold an LFS pointer. Discovery never downloads. A matching pointer suffices for offline metadata. Verify actual bytes for playback and release. Use [explicit recovery](../../src/assetkit/README.md#historical-source-recovery) for archived inputs. |

[Workspace](../../src/assetkit/workspace.py) adds delivery and curation for impact queries. Keep catalog validation and Gallery adapters there or in the calling tools. The [package initializer](../../src/assetkit/__init__.py) loads public exports on demand so declaration lookup remains independent.

## What a package declares

A movable directory owns one `asset.record.json` with integer `schemaVersion: 2` and a nonempty `assets` array. A top-level `assetId` is invalid. Each export needs a local path, a recovery locator or both. See [AssetKit’s record contract](../../src/assetkit/DESIGN.md#record-contract) for required metadata.

Use exactly three fields for a governed export reference, for example `{"asset":"anatomy:s1127:thyroid","revision":"r04","export":"thyroid"}`. Reserve `anatomy:s1127:thyroid@r04:thyroid` for CLI input and display. Lessons retain their delivered filename, transform, compatibility requirements and expected pin.

| Input | Representation |
| --- | --- |
| Several records own files in a shared dated directory | Put one declaration at their common maintained package root. For the [marrow comparison](../../assemblies/marrow-comparison/asset.record.json), keep distinct asset IDs for the femur exterior, container and trabecular reference. Reject overlapping file ownership across nested packages. |
| A part, recipe or other package consumes a governed mesh | Bind to the exact export ref. Retain the input pin, part selectors and coordinate evidence wherever they constrain the use. |
| Input is a script, original atlas member, diagram or source manifest | Keep its source ID, rights and pin. Use a package-relative member for owned inputs. For shared inputs, retain an explicit owner-scoped locator (for example, a dataset and member or a Git revision and path for an immutable script). Migrate a live path when its owner can resolve a stable member. |
| Historical input has been archived | Keep original provenance, pin and exact recovery locator. Keep archive member names as issued. Transport owns archive identity and recovery verification. |

A package input ref can carry `sha256` and `bytes` alongside the three-field
reference. Supply both together. The registry checks both against the referenced
export before any consumer opens its bytes. A package may use
`{"owner":"sources/datasets/example","member":"source.obj"}` in a source or
evidence path field for a shared tracked file outside governed packages. Use an
export reference for a governed input. The named owner must contain the member. Recipes and export `localPath` fields stay package-relative.
A direct source with an immutable recovery locator may omit its local path.

Safe local paths forbid absolute paths, parent traversal, symlink escape and crossing into a nested package’s ownership. Apply the rule to recipe evidence, reviews and ancillary files as well as exports. Historical path strings retain their meaning in the checkout or archive where they were recorded.

**Active reader contract.** Discovery, validation, build and sync require an explicit v2 envelope. For a historical v1 record, use the checkout that issued it. The original record and its repository-relative paths retain their meaning there.

## Consumers and delivery

- **Lessons and assessments.** A lesson pins an exact export where playback requires exact bytes. An assessment also identifies its task and reviewed evidence. Preserve assessment identity across a move. Where a digest covers a path-bearing historical assessment, retain that signed-off record and bind it from the current selection. Recompute a changed assessment through the existing [promotion workflow](../guides/teaching-assessments.md).
- **Diagrams and lesson-owned material.** Their owners supply stable item IDs and exact member pins to teaching and Gallery. Repository-side input preparation resolves each item through its owner. A diagram needs an AssetKit record only if its author chooses to publish it as a governed asset.
- **Gallery admission.** Bind governed rows to export refs and pins. Give other rows a Gallery-owned stable entry ID with their reader routes, evidence, pin and disposition. Preserve each of `replay-only`, `historical`, `frozen`, `unavailable` and `delivery-only`. A matching hash establishes byte equality. Each reader still needs an admission decision. [Gallery validator](../../src/assetkit/gallery.py)
- **Isolated Gallery build.** [Input preparation](../../sites/anatomy-gallery/tools/gallery_runtime.py) resolves bindings for the [Node compiler](../../sites/anatomy-gallery/tools/compile_library.mjs). Keep AssetKit and Pydantic out of the isolated build. Test missing and inconsistent bindings in the [framework fixture](../../tests/test_model_survey_framework.py).
- **Public delivery.** Preserve [asset routes](../gallery/routes-and-api.md#data-and-file-endpoints), pack keys and issued aliases. For parity, compare the [finished manifest](../../sites/anatomy-gallery/tools/pack_gallery.mjs), including HTML and every pack. Version frontend changes separately.
- **Imports and storage.** Preserve [import identity and overrides](../WORKFLOW.md#import-and-source-integrity). Migrate texture input pins, LFS rules and hygiene exemptions with the package. Exercise changed bytes, two distinct members with identical bytes and [Git-pinned recovery](../../transport/README.md) from a matching pointer, including historical commits.

## Migration and acceptance

Before moving a package, agree on the mapping and record the base revision, declarations and live readers. Keep [atlas roots stable](../WORKFLOW.md#ownership). Verify these properties through the [repository gates](../WORKFLOW.md#verification) and affected readers.

1. With the old directory absent, discover the same declarations with and without Git metadata. Check ownership, dependencies, placement, provenance and pins. Reject duplicate owners, malformed refs, mismatches and pointer-only playback.
2. Rebuild and restore into fresh locations. Compare every affected teaching task, public name, admission disposition, reader route and delivered member. Exercise restricted and unavailable downloads.
3. Preserve signed evidence and issued release identities. Replay frozen consumers from their recorded revision. See the [original migration plan](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/architecture/location-independent-packages-spec.md#migration-and-acceptance) for mixed-version and converter tests.

The [Slice 2 mapping](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/docs/architecture/location-independent-packages-slice-2.json) covers the marrow assembly, hypothalamus–pituitary exports and original terminal-airspace archive member. Replay it at `d443bfd9` only. The historical converter rejects ambiguous owners and unmapped fields. A repeat preview compares entire destination digests.

## Repository-wide migration

The 2026-12-03 cutover preserved 596 export identities across 130 v2 declarations. Nine earlier declarations shared three family roots. Use [AssetKit](../../src/assetkit/README.md#quickstart) for current counts.

The [runtime handoff](../../records/campaigns/runtime-consolidation-handoff.md) began with 136 declarations. Four already used v2. The [first in-place conversion](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/docs/architecture/location-independent-packages-in-place.json) at `b72146ae` migrated 45 more. The final cutover was based on `754e9881`, which includes the accepted [universal-atlas policy](../adr/0003-universal-atlas-base-and-reuse.md).

| Batch | Local revision | Result |
| --- | --- | --- |
| [In-place readers](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/docs/architecture/location-independent-packages-batch-1.json) | `06b4921e` | 41 declarations converted. An asset-scoped ancillary locator follows the provider when it moves. Gallery binds the issued source metadata to the current source row. |
| [Structural moves](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/docs/architecture/location-independent-packages-batch-2.json) | `44373fd4` | 13 declarations became seven. The skeletal teaching, joints and peripheral nerve families own three multi-asset records. The [cardiac exterior](../../heart/exterior-presentation/) owns both revisions. Signed assessments keep their issued paths and resolved byte identities. |
| [Digest-pinned readers](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/docs/architecture/location-independent-packages-batch-3.json) | `df59c5d2` | 33 declarations converted. The s1233 spleen owns its historical GLB, and the three pregnancy owners use a shared torso implementation. All 32 Worked visits selected three-field export refs. |
| Reader retirement | V2 cutover | Discovery, build, validation, sync and the recipe reader reject v1 and absent versions. The one-time converter and its CLI remain available at the batch revisions above. |

The linked mappings are archived at `be45a4cb`. Each matches the copy in its original batch commit. To repeat a historical preview, check out its batch commit and run `uv run assetkit migration-preview` with the corresponding mapping path. New packages use the [v2 format](../../src/assetkit/README.md#package-format).

At cutover the ordinary Gallery manifest was `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09`. This covers the HTML, all 11,406 routes and all 1,685 packs. Worked replay retains catalog `b61e6487af581861734e10b14bfa062a4a471895447f46ed5a843022dd8424b4`, three exact ZIPs, 9,901 routes and 2,700 archive members. Delivery uses the issued source aliases and embedded ref field order while authoring resolves the current exports. The retired EXT1 experiment is recorded in historical Git. Active exterior changes follow ADR 0003.

For the three thyroid Worked visits, [Wave 5B Batch 1](../../records/campaigns/ultrasound-refinement/wave-5b/batch-1.md) approved the existing right internal jugular neighbor in its native voxel grid. That exemption is bound to those exact visits, export and bytes. The [provider](../../models/internal_jugular_right_s1127/README.md) retains its standalone carotid slot. The [duplex review](../../models/duplex_neck_z_anatomy/review.json) retains its signed declaration at `ff7ca09c`, with a [hash-verifiable offline copy](../../records/package-evidence/ff7ca09c/models--duplex_neck_z_anatomy--asset.record.json.original).

## Terminal airspace package move

The approved mapping moves `lessons/one-breath/terminal-study-r02/` to
the [terminal-airspace package](../../lessons/one-breath/terminal-airspaces/).
The revision ID and export pin remain the same. The package's new directory
can hold a subsequent revision under the same ownership.

The accepted teaching assessment retains its signed paths and binds the
relocated GLB and archived README through exact file pins. The generated
register and scorecard link to the current file. The Gallery packer reads the
verified checkout files through its prepared bindings and retains the issued
aliases. The original comparison input retains its teaching-media archive
member. Both checkout paths are covered by the existing GLB LFS rule.

The fresh Blender replay reproduced the GLB and clean-import coordinate
metrics. A historical Git pointer restored the exact payload from the issued
Gallery pack at the new path. The candidate manifest, HTML and every pack
matched the Slice 3 release.

[Runtime ownership](../adr/0002-promote-runtime-code-into-deep-modules.md) is independent of package relocation. Preserve the producer revision for historical Worked playback. Current Gallery builds check the [Library selection](../../reviews/ultrasound/README.md) separately. Frozen recipes retain their original coordinates and replay instructions.

[Package identity decision](../adr/0001-decouple-asset-identity-from-git-paths.md) · [Runtime ownership decision](../adr/0002-promote-runtime-code-into-deep-modules.md)
