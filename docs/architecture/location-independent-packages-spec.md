# Location-independent packages and export resolution

**Mixed-version rollout · 2026-12-03.** Of 136 package declarations, 49 use v2 and 87 still require v1. The [in-place migration](#repository-wide-migration) follows the four representative slices. The declaration registry resolves the thyroid nodule binding in a temporary tree where the package has moved. The Worked playback seal retains the exact catalog, route and member identities. The representative migration covers a shared assembly, a bundle with exact source exports, and an archived source. Gallery builds from a generated projection of export, admission and maintained task bindings. The terminal-airspace package now has a stable directory for its revisions. The [compaction campaign](../../records/campaigns/repository-compaction.md) records the migration baseline.

The thyroid nodule lesson displays the r04 thyroid mesh from subject s1127. Moving its package should change where the builder opens the file. The lesson should still select the same geometry, check the same bytes, and deliver the same player member. Changing the geometry is a different operation: the author issues a revision and the lesson owner decides whether to adopt it. [Current lesson binding](../../lessons/ultrasound-anatomy/visits/thyroid-nodule/visit.json) · [Thyroid asset record](../../models/thyroid_s1127/asset.record.json)

```text
Thyroid lesson build

Package declaration ──provides──► thyroid / r04 / thyroid ◄──selects── Lesson
                                           │
                              AssetKit resolves the ref
                                           ▼
                                Declared file and pin
                                           │
                               Builder verifies bytes
                                           ▼
                                 Sealed player member
```

## Ownership

| Concept | Owner and decision |
| --- | --- |
| Package | The directory an author can move and maintain together. Its declaration names the assets, revisions, exports and inputs it owns. One package can provide several assets. |
| Use | A lesson selects an export and its placement. A reviewer binds an assessment to an export, exact bytes and learner task. Gallery owns the decision to list or serve it. Each keeps its own evidence. |
| Release | The publisher seals public routes, member bytes, playback metadata and recovery information. A deployed player reads the sealed release independently of the authoring checkout. |

A **reference** names an export by asset, revision and export ID. A **pin** identifies bytes by SHA-256 and length. A **locator** tells a reader where those bytes may be obtained. Two assets can share a pin and retain distinct attribution or admission decisions. A package move changes a local locator. An export reference promised to exact consumers keeps its byte identity.

## Core module and interface

[`assetkit.registry`](../../src/assetkit/registry.py) provides a declaration-only entry point and a strict lookup alongside the existing tuple-based `resolve_export()` used by legacy callers.

```python
class AssetRegistry:
    @classmethod
    def discover(cls, repo: Path) -> Self: ...
    def require_export(
        self, ref: ExportRef, *, expected: BytePin | None = None
    ) -> ResolvedExport: ...

# Immutable values returned by the registry.
class BytePin:
    sha256: str
    bytes: int

class ResolvedExport:
    ref: ExportRef
    pin: BytePin
    local_path: Path | None
    recovery: RecoveryLocator | None
    frame: CoordinateFrame | None
    voxel_grid: VoxelGrid | None
    parts: tuple[Part, ...]
    provenance: Provenance
```

A lesson builder opens the registry once per build. This example uses the real thyroid binding with its old record path removed.

```python
registry = AssetRegistry.discover(checkout)
thyroid = registry.require_export(
    ExportRef(asset="anatomy:s1127:thyroid", revision="r04", export="thyroid"),
    expected=BytePin(
        sha256="ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5",
        bytes=106232,
    ),
)
```

**Discovery.** Walk the supplied directory once using the filesystem. Read declarations in deterministic path order, including newly authored packages. Use the same walk for a checkout, an unpacked tree or a temporary fixture. The [discovery module](../../src/assetkit/discovery.py) owns explicit exclusions: prune `.git`, `.venv`, `.artifacts`, `.local`, `node_modules`, `__pycache__`, `src` (including the pilot fixtures), fixture subtrees and generated build directories. Apply exclusions below the supplied root and skip directory symlinks. Membership is independent of Git, ignore files and subprocesses. Rebuild the index after edits.

**Lookup.** Register every owned asset ID before following a cross-package ref. Reject duplicate owners (report both records), duplicate revision/export keys, malformed pins, unsafe paths and unresolved dependencies. Reference binding is an indexed lookup and does not recursively build dependencies. A recipe planner that traverses build inputs must detect a build cycle and report its chain. A use, review or reverse impact link creates no build edge. Unknown references and mismatched expected pins raise `AssetKitError` identifying the ref and the conflicting values. Legacy directory inference remains available to exploratory queries. Exact resolution requires a declaration.

**Placement and provenance.** One lookup supplies the effective frame (export override, otherwise revision frame), the export’s voxel grid and parts, and the revision’s provenance. Reuse the registry’s existing types. Each `Part` carries its selectors and any part-specific provenance. Preserve absent frame or grid values. The lesson checks the returned metadata against its own placement requirements before opening the mesh.

**Bytes and recovery.** `require_export` compares the consumer pin with the owner declaration. Its local path, when declared, is absolute and contained by the package root. It may name a missing file or an LFS pointer. A recovery locator, when declared, identifies a collection and member or an immutable Gallery route. At least one locator is required. A builder uses the existing [artifact checks](../../src/med_assets/artifacts.py) at the point of reading. Offline metadata validation can accept a matching pointer. Playback and release assembly require verified payload bytes. Transport checks recovery evidence and handles explicit restoration. A missing local file never triggers a download during discovery.

**Dependency direction.** The registry reads declarations and basic artifact types. It can resolve the thyroid export with Gallery, lesson, review and transport catalogs absent. The [Workspace](../../src/assetkit/workspace.py) composes the registry with delivery and curation to answer “who uses this export?” Gallery’s repository-side input preparation resolves admission against the registry and passes JSON to the isolated compiler. Keep recovery-catalog validation and legacy Gallery adapters on this caller side. The [package initializer](../../src/assetkit/__init__.py) loads each public export on demand, and the registry tests check the import boundary in a fresh interpreter.

## What a package declares

The approved package boundary is the directory that moves together. It contains one `asset.record.json`. Every v2 record requires a nonempty `assets` array, including a single-asset package. A top-level `assetId` is invalid in v2, even if `assets` is also present. Local paths resolve from that directory. The excerpt shows the identity and location fields of one export. Unshown fields retain the current contract for rights, provenance, frames, parts, recipes and qualifications.

```json
{
  "schemaVersion": 2,
  "assets": [{
    "assetId": "anatomy:s1127:thyroid",
    "revisions": [{
      "revisionId": "r04",
      "exports": [{
        "id": "thyroid",
        "localPath": "exports/r04/thyroid_gland.mesh",
        "sha256": "ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5",
        "bytes": 106232
      }]
    }]
  }]
}
```

Every authored JSON export reference has exactly three fields. For example, a cross-package `sources[].ref` or `parts[].sourceRef` can hold `{"asset":"anatomy:s1127:thyroid","revision":"r04","export":"thyroid"}`. Lesson and Gallery refs use the same object. Drop the v1 reader’s `record` field at migration. Reserve `anatomy:s1127:thyroid@r04:thyroid` for CLI input and display. A lesson keeps its delivered filename, transform, compatibility requirements and expected pin.

| Existing arrangement | Proposed representation |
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

**Mixed-version rule.** Read v1 paths with their original repository-relative meaning. The strict interface can return a v1 export with a complete pin and a locator contained by its owner. Report an unsupported layout when a v1 export falls outside that root. Its existing reader continues to work until its owner migrates. An automatic conversion must surface that case for review. It must also preserve source IDs referenced by revisions, even where their inputs have no export ref of their own.

## Consumers and delivery

- **Lessons and assessments.** A lesson pins an exact export where playback requires exact bytes. An assessment also identifies its task and reviewed evidence. Preserve assessment identity across a move. Where a digest covers a path-bearing historical assessment, retain that signed-off record and bind it from the current selection. Recompute a changed assessment through the existing [promotion workflow](../guides/teaching-assessments.md).
- **Diagrams and lesson-owned material.** Their owners supply stable item IDs and exact member pins to teaching and Gallery. Repository-side input preparation resolves each item through its owner. A diagram needs an AssetKit record only if its author chooses to publish it as a governed asset.
- **Gallery admission.** Bind governed rows to export refs and pins. Give other rows a Gallery-owned stable entry ID with their reader routes, evidence, pin and disposition. Preserve each of `replay-only`, `historical`, `frozen`, `unavailable` and `delivery-only`. A matching hash establishes byte equality. Each reader still needs an admission decision. [Gallery validator](../../src/assetkit/gallery.py)
- **Isolated Gallery build.** Resolve refs once in the AssetKit-enabled [input preparation](../../sites/anatomy-gallery/tools/gallery_runtime.py). Extend its generated `assetkit-exports.json` with the resolved bindings the [Node compiler](../../sites/anatomy-gallery/tools/compile_library.mjs) needs. The isolated build reads that projection alongside the other release inputs. Keep the registry’s typed Python implementation and the existing [RGC-008 import boundary](../../records/work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md). The lightweight teaching reader and isolated build need only their existing dependencies.
- **Public delivery.** Keep the public route `/assets/<sha256>/<name>` and its release pack key `assets/sha256/<pack-sha256>`. The compiler may generate the old path aliases needed by the [browser catalog](../../sites/anatomy-gallery/app/src/content/gallery/catalog.js) and pinned Worker from preserved release inputs. Scope those aliases to delivery compatibility. Compare the **finished** manifest, including the HTML pin, and every pack against the baseline. If a new frontend changes HTML, stop the parity slice and propose a separately versioned release. [Release packer](../../sites/anatomy-gallery/tools/pack_gallery.mjs)
- **Imports and storage policy.** Keep the original checksum list and import manifest immutable. Bind each retained original by import identity and original member name to its current package member or recovery locator. Carry forward later overrides with both original and current identities. Move texture-extraction input pins to the relevant package. Exercise a changed member and two distinct members with identical bytes. Migrate path-based LFS and repository-hygiene exemptions for each moving package. Preserve Git-pinned fetch, including historical commits, and require the expected pointer for hydration. [Import contract](../WORKFLOW.md#import-and-source-integrity) · [Transport contract](../../transport/README.md)

## Migration and acceptance

Run each implementation slice after the compaction baseline lands on main. Pin the actual start commit and inventory declarations, dependencies and reader dispositions there. Compare both successes and expected failures through the existing [repository gates](../WORKFLOW.md#verification).

| Slice | Evidence required before expanding |
| --- | --- |
| **1. Thyroid pilot** | Add the narrow registry interface, adapt v1 reads, convert the thyroid declaration and update the real lesson binding. Move the package so the old path is absent. Discover the same declarations in a checkout and a copy without Git metadata, with fixture and scratch declarations excluded. Resolve once without Gallery. Compare frame, voxel grid, placement, delivered name and member bytes. Reject invalid v2 shapes, string refs, duplicate owners, unknown refs, wrong pins, unsafe paths and pointer-only playback. |
| **2. Representative packages and readers** | Convert a shared-directory assembly, a consumer bundle and a recovery-backed source. Exercise read, build, sync and validation with mixed v1/v2 records. Reconcile logical IDs, pins, ownership, provenance and reader sets on both sides. Have a deterministic migration preview report every unmapped field or ambiguous owner. Stop on either. Apply reviewed changes as a unit and verify a repeat preview is empty. Retire v1 once surviving records and supported readers pass. |
| **3. Gallery and teaching** | Generate the bindings with AssetKit. Exercise the isolated assembly path in the [framework fixture](../../tests/test_model_survey_framework.py) using those inputs with AssetKit and Pydantic unavailable. Reject a missing or inconsistent binding. Compare every admission disposition, reader route, assessment/task binding, public name and availability. Exercise both a model and a portrait, archived recovery, an unavailable download and a restricted asset. Compare the finished release and Worked playback to their pins. |
| **4. Optional physical move** | Select a package with a concrete maintenance benefit. Agree on its mapping, migrate remaining live consumers and policy exceptions, check original coordinates and restore into a fresh location. Update the [path-stability policy](../WORKFLOW.md#ownership) for the qualified scope. Atlas moves retain the acceptance criteria of [AG-ATL-001](../../records/work-items/items/AG-ATL-001-rehome-imported-atlases.md). |

The [Slice 2 preview mapping](location-independent-packages-slice-2.json)
combines the marrow lineages at their existing assembly root, keeps the
hypothalamus–pituitary bundle's source pins on its two exact exports, and binds
the terminal-airspace comparison input to its issued teaching-archive member.
Run `uv run assetkit migration-preview docs/architecture/location-independent-packages-slice-2.json`
at Slice 2 commit `d443bfd9` to check the reviewed destinations. The terminal
package's old directory and record digest belong to that checkout. The preview
withholds writes on unmapped fields or ambiguous ownership. A repeat preview
compares each entire destination record with its reviewed result digest. The
live marrow and stalk README pins follow their restore and verification
instructions. The mapping retains both original digests and the issued reviews
retain their original evidence.

## Repository-wide migration

The [runtime handoff](../../records/campaigns/runtime-consolidation-handoff.md) at `d4e0ba05` is the baseline. Its 136 discovered declarations comprised four v2 and 132 v1 records. The [in-place mapping](location-independent-packages-in-place.json) converts 45 declarations with 63 revisions and 66 exports at their existing locations. It also binds the L3 vertebra's governed input to the Workshop's exact vertebra export. The target hashes cover complete declarations. Each of the ten evidence updates records both hashes, covering nine READMEs and the regional teaching trial script. Historical reviews retain their original pins.

Run the following from the migrated checkout. A successful repeat returns empty inputs, writes, retirements and issues. To reproduce the initial proposal, run the migrated CLI with `--repo` pointing to an unpacked `d4e0ba05` tree and pass the **absolute** path of the mapping in the migrated checkout.

```sh
uv run assetkit migration-preview docs/architecture/location-independent-packages-in-place.json
```

All 45 declarations passed strict registration and sync proposed zero export changes. All 596 exact exports retained their keys, resolved file identities, frames, voxel grids, parts and provenance. In pointer-only trees the consumer and curation indexes, reverse lookups for every export and Gallery bindings matched the handoff. The hydrated candidate reproduced the full Gallery manifest `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09` and all 1,685 packs.

### Remaining ownership and reader work

Keep the v1 reader available for all 87 outstanding records. The provisional in-place preview separates them into three groups. Qualify a group together with the readers that observe its declaration bytes or fields.

| Records | Evidence from the remaining declarations | What closes the group |
| ---: | --- | --- |
| 55 | The preview reports an unmapped field or a file outside its permitted owner. Twelve exports span package boundaries across 11 declarations. Two pregnancy packages also share an executable recipe in a third package. | Agree the ownership mapping for split lineages. Map non-export records, rights and review files to an explicit source identity. Validate recipe and ancillary paths and repeat the preview with zero issues. |
| 20 | Another package, an issued review, the Wave 5 metadata lock or the current Worked receipt cites the exact declaration digest. | Preserve the cited declaration at its historical revision, migrate each live reader and qualify any new current receipt against the existing catalog and member bytes. |
| 12 | Their declarations have a prospective v2 mapping. Worked visits still cite the owner path, or the owning recipe or witness reads v1 fields. | Migrate the authoring references and reader together. Preserve each issued player's embedded reference, placement and payload, and rerun the normal recipe or witness. |

For the parallel skeletal, joint and peripheral-nerve layouts, the common assembly or family directory is a candidate multi-asset root, following the marrow example. The s1233 spleen needs a different mapping. Its historical GLB sits inside the HRA owner's directory and its current mesh sits in its own package. Move the historical member into the s1233 package while preserving the issued alias, subject to the physical-move checks above. The cardiac exterior similarly needs one maintained root for its two revision directories. The early and late pregnancy owners need local recipe entry points or a shared implementation with owned entry points. These mappings remain proposals.

For the breast and axilla pilot, the [breast declaration](../../models/breast_ultrasound/asset.record.json) cites the HRA breast declaration and attribution evidence. The [axilla declaration](../../models/axilla_ultrasound/asset.record.json) cites the HRA lymph-node declaration, attribution and selection evidence. An export ref identifies the mesh. These ancillary evidence files still need stable locators before those declaration bytes can change.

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

**Runtime consolidation is independent of package relocation.** Shared Python playback verification lives in [med_assets.ultrasound](../../src/med_assets/ultrasound/). The [AssetKit ultrasound package](../../src/assetkit/ultrasound/) owns repository inventory and scope checks. [The ultrasound runtime package](../../packages/ultrasound-runtime/) owns browser source and shared Node chapter readers. The [Ultrasound Anatomy lesson](../../lessons/ultrasound-anatomy/) owns the maintained visit data. Workbench and Gallery’s repository-side preparation use the registry and verify actual playback inputs, including dynamic loads. Historical Worked receipts preserve their producer revisions. Compare every issued route and member digest when resealing the current receipt after a move. The [Body Systems lesson](../../lessons/body-systems/) owns the teaching-media checksum list and its [transport locator](../../transport/collection-archives.json). Frozen recipes keep their original source coordinates and replay instructions.

[Package identity decision](../adr/0001-decouple-asset-identity-from-git-paths.md) · [Runtime ownership decision](../adr/0002-promote-runtime-code-into-deep-modules.md)
