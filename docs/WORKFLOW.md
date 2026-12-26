# Architecture and workflow

## Ownership

### Target layout

| Owner | Scope |
| --- | --- |
| [Models](../models/), [assemblies](../assemblies/), [diagrams](../diagrams/) | Editable inputs, exports, recipes, parts and registration. |
| [Body](../body/) and [heart](../heart/) | Imported packages with stable coordinates and public identities. [Keep both original atlas roots](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-ATL-001-rehome-imported-atlases.md). |
| [Lessons](../lessons/), [experiments](../experiments/), [reviews](../reviews/) | Teaching sequences, bounded trials and their findings, limitations and evidence. |
| [Sources](../sources/) and [transport](../transport/) | Shared inputs, licenses, provenance, delivery and recovery. |
| [Gallery](../sites/anatomy-gallery/) and [Workbench](../sites/workbench/) | Published and local experiences respectively. Keep publishing checkouts and inline media ignored. |
| [Shared contracts](../src/med_assets/), [ultrasound runtime](../packages/ultrasound-runtime/) and [tools](../tools/) | Reusable operations, player and repository commands. Keep case and package parameters with their owners. |
| [Tests](../tests/) and [workflows](../.github/workflows/) | Regression fixtures and hosted checks. Gallery owns its browser checks. |
| [Docs](./) and [records](../records/) | Product requirements and practices in docs. Decisions, campaigns and open work in records. |

Use [AssetKit](../src/assetkit/README.md) to find reusable assets and trace dependencies.
Keep identity-bearing roots stable. Before a [package move](architecture/location-independent-packages-spec.md#repository-wide-migration),
agree on the mapping and verify live readers, archive restore, storage policy and exact delivery.
Preserve snapshot layouts where replay requires them.

## Maintaining an asset

| Change | Edit | Verify the result |
| --- | --- | --- |
| Rebuild an export or lesson plate | Start with the package README and its recipe. Keep the selected inputs, camera, tolerances and export identity there. Use the existing [portable](../tools/rebuild_asset.py) or [Blender](../tools/rebuild_mesh.py) rebuild command when it supports the operation. | Replay into a fresh directory. Compare exact output bytes or the package’s declared geometry, motion or pixel tolerances. The [dependency check](../tools/verify_recipe_dependencies.py) follows the maintained recipe inputs. |
| Accept a reviewed teaching task | Put the observation and evidence with the exact export. Preview and apply the [promotion](guides/teaching-assessments.md) to select a starting file or retain an alternative. | `uv run assetkit review check` resolves every accepted export/task and compares the generated register and scorecard. |
| Make the revision available in Gallery | Declare the package, revision route, rights and teaching evidence in the [Gallery release inputs](gallery/asset-library.md#making-a-release-selection). The compiler assembles the Library, studies and resources for the selected release. | [Build the local release](../sites/anatomy-gallery/README.md#restore-and-build-locally) and check its model, evidence and behavior. Public download and upload admission have their own [transport acceptance](../transport/README.md#upload-acceptance). |
| Restore or retire a file | Check its known readers with `uv run python tools/verify.py retained PATH`. For archived members, use the [collection restore command](../transport/README.md#restore-an-archived-collection). | Verify the restored bytes, or migrate the remaining readers and exercise them. The [retention policy](#retention) covers public URLs, source records and unique evidence. |

The [artifact module](../src/med_assets/artifacts.py) owns path checks and file identity. Metadata checks can use an LFS pointer. Delivery and restore verify the actual bytes. [Display derivatives](../sources/display-derivatives.json) bind an output to its source, recipe and expected identity.

Pin parameters, inputs, outputs and scientific dependencies in the owning recipe.
Share common algorithms across packages as in the [maternal mesh runner](../src/med_assets/ultrasound/maternal_mesh.py).
Pin the runner in each recipe and its entry point in the package record.

### Governance records

| Record | Ownership and use |
| --- | --- |
| [AssetKit package declarations](../src/assetkit/README.md) | Package owners maintain exact revisions, exports, provenance and recipe inputs in their `asset.record.json` files. |
| [Library admission](../sites/anatomy-gallery/library-admission.json) | Gallery owns the issued delivery aliases, retained entry IDs and dispositions. Repository-side preparation resolves governed export refs and their pins. The isolated compiler checks its readers against those bindings. The admission plan carries retained dispositions into the proposed ledger. |
| [Public delivery index](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json) | The source index authorizes the published asset routes. Gallery assembly copies its exact bytes to the generated `r2-trial.json` used by the Worker. |
| [Accepted assessments](../reviews/teaching-assessments/current-assessments.json) and [maintained selections](gallery/maintained-selections.json) | The promotion workflow records the accepted review, attribution and selection. It generates the [teaching register](gallery/maintained-models.md) and [scorecard](../records/campaigns/teaching-asset-review/current-coverage.md) from those records. |

The three ledgers use valid JSON with sorted object keys and one entry per line. Array order follows the source declarations. The offline gate checks the serialized format. Run `uv run python tools/format_governance.py --write` to format authored ledger edits.

### Asset releases

Give new releases of a reusable asset a semantic version (`MAJOR.MINOR.PATCH`) within its lineage. Keep development revision IDs such as `r05`. The package identifies which exact revision and exports a release contains. Existing revision links and review bindings continue to identify those inputs.

Choose the increment by what a consumer must change. A coordinate-frame change that forces a scene to reposition the asset is **major**. Adding an optional shape key while existing controls still work is **minor**. Correcting a surface defect while preserving placement, named parts and controls is a **patch**. Lessons and assessments pin the revision and export they used, even across compatible releases.

Use [collection maintenance](guides/collection-maintenance.md#revisions-and-editable-masters)
to select revisions, preserve editable inputs, attribution and replay, and retire idle experiments.

## Asset admission

Record the learner task, observable improvement, owner, review and storage costs.
Follow [ADR 0003](adr/0003-universal-atlas-base-and-reuse.md). Prefer an unchanged
base or named part, then a parametric pose. Store only the differing geometry
when neither suffices. Document the closest asset IDs and matched evidence.
Migrate readers and [retire](#retention) superseded meshes without reconstruction shims.

| Deliverable | Acceptance evidence |
| --- | --- |
| Every asset | Editable source or identified inputs, exact export, replay and [credits and terms](#import-and-source-integrity). Cite anatomical claims. Label inferred features, schematics and generated concepts. |
| 3D assembly | Units, axes, laterality, frame or transforms, and authored joins. Clean reimport shows parts alone and together. Claimed routes have visible junctions and traceable continuity. Disclose unresolved gaps, collisions and occlusion. Limit continuity claims accordingly. |
| Related 3D views | Consistent materials, matched-scale isometric and straight orthographic views by default, and sections or alternate angles for hidden relationships. [Visual comparisons](#visual-comparisons). |
| Diagram or lesson | Required relationship visible in the diagram or learner action demonstrated in the running lesson. |

- **Ultrasound acquisitions** · Use the [sweep and tour modeling standard](gallery/use-cases/ultrasound-anatomy.md#3d-modeling-standard-for-sweeps-and-tours) when choosing or changing scan anatomy. It defines the acquisition-specific evidence to use with the shared rubric.

## Blender workflow

Follow the [shared Blender workflow and MCP setup](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/blender.md).
Use the Blender version pinned by the recipe. Record accepted edits in that
recipe or source. Replay from clean inputs, reimport the actual export and
check [matched views](#visual-comparisons).

## Verification

Follow [local checkout](../README.md#local-checkout) for Python 3.12, uv, Git LFS,
Node 24, npm, `cc` and the isolated raster environment. Run from the repository
root with assertions enabled. Use `uv run` for project Python commands.

The verifier summarizes passing checks, keeps command stderr visible and
shows captured output for failures. Add `--verbose` for individual Python
tests and full command output. Use `pytest -v` for per-test AssetKit results.

| When | Gate | Acceptance |
| --- | --- | --- |
| Every change | `uv run python tools/verify.py offline` | [Verifier](../tools/verify.py) runs regressions, lint, types, builds, teaching, recipe, ultrasound, LFS and staging metadata checks. Supports shallow pointer checkouts. |
| Staged changes | `uv run pre-commit run` | [Selected hooks](../.pre-commit-config.yaml) check style, types and hygiene. |
| AssetKit | `uv run pytest src/assetkit/tests` | Run alongside offline CI. Restore the archived liver input for full geometry replay. |
| Broad changes with hydrated LFS | `uv run python tools/verify.py payload-integrity` | Offline gate plus SHA-256 and byte counts for every indexed LFS file and staged backup blob, and the Workshop and Cardiac texture checks. Unresolved pointers and missing staged blobs fail. |
| UFF dental changes | `uv run python tools/verify.py dental` | Separate suite including the actual pinned GLB hash. Use an isolated environment with [UFF requirements](../models/dental_specimens/uff_tomo1b/recipes/requirements-uff.txt). Missing dependencies leave coverage unavailable. |
| Changed recipes, consumers or recovery | Owning recipe and stable entry points | Representative source → export → clean reimport, consumer behavior and changed failure paths. Major refactors and releases need full applicable checks. |

- **Index** · Stage deliberate retirements before verification.
- **Choose the control** · For each proposed gate, name the property, reference, tolerance and decision a failure would block. Run a teaching check on the released asset in the same saved view, pose and pressure state before using it to reject a replacement. For a decimation check, compare the reduced mesh with its own full-resolution fit. A difference from an older fit can guide visual review. Apply a cross-fit limit only when the teaching task defines one.
- **Reuse geometry evidence** · Record the qualified mesh digest, acquisition and pose inputs, and measurement code and settings. Carry the result forward while those inputs match. When only a catalog or visit binding changes, check which mesh and pose that reader actually loads.
- **Verify delivery** · Exercise affected readers and failure paths during editing. Run all required gates on the assembled candidate for each independently delivered slice. If it changes after verification, repeat the checks affected by the change and any gates required for the final revision. Verify delivered bytes and inspect the named learner views. Record unavailable checks.
- **Scope** · Offline coverage is selective. The scorecard verifies declared display bindings and source identities. Gallery assembly and serving verify actual display bytes. Payload coverage proves local LFS byte identity and exact embedded texture recovery. Geometry, pixels, anatomy, runtime and availability require their own evidence.

## Import and source integrity

Keep the original import path, checksum, attribution and coordinates. A change
in storage leaves the import identity intact. Record a content override only
when the retained file changes. Refresh dependent evidence pins and record
the commit that contains the new bytes.

For files that leave the checkout, follow [retention](#retention). The [editable Blender sources](../transport/README.md#editable-blender-sources)
use verified collections. The [UV layouts](../transport/README.md#uv-layouts)
rebuild from frozen scenes. The [spatial review](../body/2d-v4/whole-body-anatomy-v4-spatial/README.md#review-and-historical-identities)
preserves its findings and points to the original revision.

| Record | Contract |
| --- | --- |
| [Original checksums](../sources/imports/SHA256SUMS), [import manifest](../sources/imports/asset-manifest.json) | Immutable 2026-10-22 import, 591 extracted members. Earlier records retain original archive identities. |
| [Current overrides](../sources/imports/current-import-overrides.json) | Historical changed paths record original and current hashes, reason and change commit. LFS entries also record `currentBytes`. The import ledgers preserve provenance. The Workshop and Cardiac texture checks still use the original checksums. |

- **Asset identity** · Preserve coordinates, transforms, materials, textures, source → export bindings, attribution and full source-specific licenses. See [source records](../sources/).
- **Public tree** · Use public-source or authorized evidence. Keep credentials, private/signed URLs, conversations and personal/internal paths outside Git.

## Review records

Keep the review with the [owning package](../src/assetkit/README.md). Use
[promotion](guides/teaching-assessments.md) to bind a teaching decision to the
exact export and task. Pin each image to its artifact and scope review identity
to the affected case or parts. See [metadata-only changes](../reviews/accounting/2026-10-23/README.md).

Record missing structures, limits, failure, cause or hypothesis, fix and retest.
Distinguish technical, visual, clinical, runtime and publication results.
Motion claims require samples of the relevant transform, rig or deformation.

## Visual comparisons

### Body-system gallery rubric

Use the [teaching-asset rubric](guides/asset-quality.md) for fidelity, form and surface, teaching readability, and mesh economy. Use the [visual quality target](guides/visual-quality-target.md) for expected 3D mesh appearance, [scan-derived surface refinement](guides/scan-surface-refinement.md) for CT-to-mesh smoothing, sculpting and retopology, and the [gallery design guide](gallery/design.md) for discovery, inspection and handoff between collections.

### Evidence for comparison

| Goal | Required evidence |
| --- | --- |
| Valid geometry and teaching use | Source deviations, inferred reconstruction and tolerances tied to source resolution and intended use. Geometry simplification shows benefit and quality cost. Use soft efficiency targets unless the use requires a hard limit. |
| Representative export | Actual export reimported cleanly. Match camera, scale, projection, lighting, exposure and background. Bind artifact/evidence hashes and record decoded tolerances. For material-only geometry claims, compare meshes and transforms. |
| Readable comparison | Labeled **Original / Updated** overview and relevant detail with a short what/why caption. Close-ups use matched crop and zoom and an overview locator. Anchor legible labels to visible evidence. Verify legends and grayscale readability. |
| Bounded claims | Label source annotations, illustrative colors, inferred structures and fresh rerenders. Assess accessibility and runtime separately. Report bytes, triangles and build cost separately from measured runtime. Desktop is the primary target unless scope specifies otherwise. |
| PR evidence | Embed representative, authorized views for assets and visible changes. Reuse valid evidence. Record screenshots as inapplicable for docs-only or nonvisual changes. |

- **Credits** · Adapted from [lookdev](https://github.com/arjun988/blender-skills/blob/8f778d2405a214b508d4c7d80742be8e43acdd52/.claude/skills/lookdev/SKILL.md) and [qa-review](https://github.com/arjun988/blender-skills/blob/8f778d2405a214b508d4c7d80742be8e43acdd52/.claude/skills/qa-review/SKILL.md), blender-skills contributors © 2026, [MIT](https://github.com/arjun988/blender-skills/blob/8f778d2405a214b508d4c7d80742be8e43acdd52/LICENSE).

## Runtime and delivery boundaries

| Boundary | Owner and completion |
| --- | --- |
| Offline PR CI | [Workflow](../.github/workflows/offline-verification.yml). Every PR runs the read-only offline gate. |
| GitHub Pages | [Pages CI](../.github/workflows/pages.yml) verifies the portable Guides build on PRs. Changes merged to main publish to Pages using the [approved public inputs](../sites/workbench/delivery/README.md#github-pages-from-main). |
| Gallery browser integration | [Gallery browser checks](../sites/anatomy-gallery/README.md#recipes-and-checks) exercise the maintained viewer and teaching surfaces. The [Gallery viewer lock](../sites/anatomy-gallery/viewer.lock.json) pins the shared local Three.js inputs. |
| Ultrasound player runtime | [Package tests](../packages/ultrasound-runtime/README.md) check the slicer and B-mode renderer. The shared Workbench check compares both regional screens. Gallery verifies Library exports and review figures. Frozen playback has a separate [on-demand check](../sites/workbench/README.md#build-and-serve). |
| Historical runtime evidence | The [archived Firefox run](../reviews/runtime/2026-10-23-software-ci-heart-lymph/README.md) retains its heart and lymph evidence and limits. |
| Missing live viewer access | Mark runtime `unverified`. Medical/dental delivery and authorized merge may proceed when other required checks, reviews, guards and known defects are satisfied. |
| Media transport | [Transport acceptance](../transport/README.md#upload-acceptance) covers reviewed Gallery uploads and exact recovery. |

## Retention

Before adding an asset or review output, name the lesson, open defect, replay,
delivery or recovery task that needs it after review. Revisit that use when
replacing a revision. A Gallery listing, Workbench card, test or import record
alone does not establish a continuing need for a checkout copy.

| Continuing use | What to keep and how to check it |
| --- | --- |
| Current teaching, qualification or unresolved defect | Keep decisive evidence in a tracked record or verified archive. Bind it to the exact [review](#review-records), export or acquisition. Preserve holds and contrary findings. Verify the surviving task and run `uv run assetkit review check` for affected teaching records. |
| Supporting comparisons | Start in [scratch](#scratch-workspaces). For authorized sharing, prefer a PR artifact on the originating PR at the tested revision. Follow the [shared delivery guide](#contribution-and-delivery). Keep restricted media private. |
| Reproducible derivative | Keep the input and recipe. Verify a fresh build against the owner's byte, geometry, motion or pixel contract before dropping the tracked output. Check the package that consumes it. |
| Editable master, replay input or issued download | Follow [storage policy](../transport/README.md#storage-policy). For a collection move, verify recovery and bind the exact member to its owner. Check metadata without local bytes, then restore and exercise the consuming recipe or download. |
| Closed trial | Keep the dated result and limits. Link the original revision if useful. For historical LFS recovery, verify a fresh fetch against the recorded digests. Preserve unique private inputs and required rollback copies independently. |

Beta compatibility is a low priority. After checking readers below, retire the
superseded asset together with its dedicated viewer, aliases, validation lists,
tests and policy exemptions. Keep shared checks and stable paths used by active
readers. Check live delivery before retiring an externally used address.

- **Audit dumps** · Keep a deterministic audit generator, a compact decision/summary ledger (counts, denominators, dispositions and open gaps), and the SHA-256 and byte count of the full report in Git. Do not commit multi-megabyte deterministically reproducible JSON or scene-occurrence dumps to plain Git (roughly >0.5 MB) unless a named offline consumer requires those raw bytes without replay; keep the raw dump under ignored `.artifacts/<outcome>/` (or an archived/LFS bundle when independent retention is required).
- **Ultrasound** · Use the [regional selection and benchmark](ultrasound/README.md) for new changes. Keep historical checks with their recorded inputs.

Run `uv run python tools/verify.py retained PATH [PATH ...]` from the repository root
to trace exact repository-relative paths. The report includes AssetKit's indexed
3D dependencies and adoptions, accepted teaching and comparison evidence,
delivery declarations, the known recipe graph, licenses,
open work items and recovery records. It reads the current checkout.
External consumers, deployed routes, dynamic lookups and current archive
availability need separate evidence before retirement. Check package globs,
discovery, links and symlink targets. Repair surviving readers and narrow any
claims that lose their evidence. Stage removals before the [verification gates](#verification).

### Scratch workspaces

Follow the [shared artifact practice](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/artifacts.md)
for ignored `.artifacts/<outcome>/` workspaces, reuse, ownership and retirement.
Use fresh outputs for each check. Record why any isolated checkout is needed and
when to retire it. Reuse a verified Gallery seal only for identical selections
and inputs unless an independent rebuild is the check. Record the manifest identity.

Run `uv run python tools/cleanup_local.py --top 15` for a read-only review of
`.artifacts/` and Gallery's `.local/`. Use `--json` for every entry and the
references found. The audit checks literal paths in tracked Markdown, JSON,
TOML and YAML, the private ultrasound installation and recovery READMEs, and
symlinks between scanned entries. It holds those targets, reserved directories,
top-level symlinks and Git checkouts for review. Check other readers separately.

Age follows the newest file, directory or link. Logical totals count each inode
once within each reported set. Reclaimable estimates include file blocks only
when every hard link is in the same review set (aged scratch or unprotected
Gallery builds). Shared blocks and open files can reduce actual savings.

Check readers, running previews and symlink targets at closeout. Remove stale
test pointers with obsolete builds. Delete reproducible scratch without
creating archives or restore scripts for it. Protect [required recovery data](../transport/README.md#artifact-backups)
and review exceptions within 30 days.

## Contribution and delivery

Check open PRs before broad changes. Use the [backlog](../records/work-items/backlog.md)
for open work and an [owning campaign](../records/campaigns/anatomy-gallery-consolidation.md)
for decisions spanning sessions. Fold completed items into that record once
their IDs, evidence and readers are preserved. Keep records that assessments
or dependencies still need. Move durable rules to the owning guide.

Commit scoped local work on the current branch. Follow shared GitHub guidance
for remote delivery. Record the decision, tested revision, decisive checks,
limits and recovery in one closeout. Include source, consumers and retention
for generated or large files. For blocked work preserve the checkpoint,
missing input and next action. Obtain applicable deletion, publication and
merge authority. Check published entry points and transport acceptance.
Close issues on acceptance or explicit retirement.

[Shared GitHub delivery guide](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/github.md) · [Shared artifact practices](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/artifacts.md)
