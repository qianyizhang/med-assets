# Architecture and workflow

## Ownership

Start with the task. For a changed export, use [AssetKit](../src/assetkit/README.md#quickstart) to find its package and trace the consumers that pin it. A package can serve several products. Each consumer owns its selection and the evidence for its use.

| Task | Source of truth | Where to check the result |
| --- | --- | --- |
| Author reusable anatomy | [Models](../models/), [assemblies](../assemblies/) and [diagrams](../diagrams/) own editable inputs, recipes, parts, frames and exports. [Body](../body/) and [heart](../heart/) preserve the imported atlases. | [Package records](#governance-records) and [rebuilds](#maintaining-an-asset). Check [sources and licenses](../sources/README.md). |
| Find or review an export | [AssetKit](../src/assetkit/README.md) resolves package declarations. [Reviews](../reviews/README.md) hold scoped findings. | [Local library](../sites/assetkit/README.md), [comparison decks](../packages/review-deck/README.md) and [teaching assessments](guides/teaching-assessments.md). |
| Publish a lesson in Anatomy Gallery | [Lessons](../lessons/) own the teaching sequence and bindings. [Gallery](../sites/anatomy-gallery/README.md) owns public routes, admission and release assembly. | [Body Systems plates](../lessons/body-systems/README.md), [other lesson checks](gallery/use-cases/README.md#lesson-checks) and [Gallery browser checks](#runtime-and-delivery-boundaries). |
| Change Ultrasound Anatomy | The [regional selection](../packages/ultrasound-runtime/regional/guided-studies.json) pins the study for [Guides and Scanner](../sites/workbench/README.md). They share the [runtime](../packages/ultrasound-runtime/README.md) and [schemas](../packages/contracts/README.md). | [Regional review](ultrasound/README.md#make-a-change) and [Guides packaging](../sites/workbench/delivery/README.md). Pages and Gallery [publish separately](ultrasound/README.md#delivery-strategy). |
| Prepare Bio OS inputs | The [admission ledger](../lessons/bio-os/README.md) binds geometry to prepared files and upstream inputs. Bio OS owns film direction. | [Handoff and rollback](../lessons/bio-os/README.md#refresh-or-roll-back). A provisional adoption grants no Gallery or teaching approval. |
| Recover or retire files | [Transport](../transport/README.md) owns storage, delivery and recovery. | [Retention](#retention) and [verified restore](../transport/README.md#restore-an-archived-collection). |

[Experiments](../experiments/) can contain active inputs. The [ultrasound case sources](../experiments/ultrasound-sweep/README.md) still support reconstruction and simulations. [Worked visits](../lessons/ultrasound-anatomy/README.md#worked-visits) preserve chapter bindings. Only [historical playback](../sites/workbench/README.md#historical-playback) needs the retired launcher.

Keep shared Python operations in [med_assets](../src/med_assets/) and repository commands in [tools](../tools/). Keep case and package parameters with their owners. [Tests](../tests/) and [workflows](../.github/workflows/) enforce the [verification gates](#verification). Keep publishing checkouts and inline media ignored.

Use [docs](./) for requirements, practices and [decisions](DECISIONS.md). Use [records](../records/) for campaign evidence and [open work](../records/work-items/backlog.md). Follow [delivery](#contribution-and-delivery) for closeout.

[Keep both original atlas roots](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-ATL-001-rehome-imported-atlases.md).
Before a [package move](../src/assetkit/DESIGN.md#moving-a-package),
agree on the mapping and verify live readers, archive restore, storage policy and exact delivery.
Preserve snapshot layouts where replay requires them.

## Maintaining an asset

| Change | Edit | Verify the result |
| --- | --- | --- |
| Rebuild an export or lesson plate | Read the package README and recipe. Use the [portable](../tools/rebuild_asset.py) or [Blender](../tools/rebuild_mesh.py) runner where supported. | Replay into a fresh directory. Compare bytes or the declared geometry, motion or pixel tolerances. [Check recipe dependencies](../tools/verify_recipe_dependencies.py). |
| Accept a teaching task | Record the observation and evidence against the export. Preview and apply [assessment promotion](guides/teaching-assessments.md). | `uv run assetkit review check` resolves accepted tasks and compares the register and scorecard. |
| Select a Gallery revision | Declare the revision route, rights and evidence in [release inputs](gallery/asset-library.md#making-a-release-selection). | [Build locally](../sites/anatomy-gallery/README.md#restore-and-build-locally). Check the model, evidence and behavior. Verify [public delivery](../transport/README.md#upload-acceptance) separately. |
| Change Ultrasound Guides | Start with the [regional study](ultrasound/README.md#make-a-change). | Compare both players and follow [selection promotion](adr/0008-promote-ultrasound-guides-by-pr.md). |
| Restore or retire a file | Trace [retained readers](#retention). For archived members, use [collection restore](../transport/README.md#restore-an-archived-collection). | Verify restored bytes or migrate and exercise remaining readers. |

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

[Governance formatting](../tools/format_governance.py) covers Library admission, the public delivery index and accepted assessments. It sorts object keys and preserves array order with one entry per line. Run `uv run python tools/format_governance.py --write` after editing these ledgers. The offline gate checks serialization.

### Asset releases

Give new releases of a reusable asset a semantic version (`MAJOR.MINOR.PATCH`) within its lineage. Keep development revision IDs such as `r05`. The package identifies which exact revision and exports a release contains. Existing revision links and review bindings continue to identify those inputs.

Choose the increment by what a consumer must change. A coordinate-frame change that forces a scene to reposition the asset is **major**. Adding an optional shape key while existing controls still work is **minor**. Correcting a surface defect while preserving placement, named parts and controls is a **patch**. Lessons and assessments pin the revision and export they used, even across compatible releases.

### Collection maintenance

[Body Systems](gallery/use-cases/body-systems.md) and [Ultrasound Anatomy](ultrasound/README.md) own their sequences, learner checks and evidence. Pin each lesson’s revision, export and parts. Repeat the affected [teaching check](guides/teaching-assessments.md) before adopting a replacement. A Library recommendation alone never changes a lesson.

Follow the [similarity review](../reviews/asset-similarity/README.md) when exports share a source or overlap. Check a disposable edit in each dependent teaching selection. Keep one maintained revision per purpose. Follow [ADR 0007](adr/0007-assetkit-lifecycle.md) for the default. Record each alternative’s consumer, required inputs and retirement condition. Keep editable masters, attribution and replay instructions with the package. Verify a fresh restore before relying on archived bytes. Offer a master for [public download](../transport/README.md#public-r2-downloads) only where rights permit.

## Asset admission

For biological models shared with other products, use [admission and refinement](guides/biological-assets.md) for molecular references, generated geometry and moving uses.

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

- **Ultrasound acquisitions** · Use the [acquisition modeling standard](ultrasound/refinement-spec.md#acquisition-modeling-standard) when choosing or changing scan anatomy. It defines the acquisition-specific evidence to use with the shared rubric.

## Blender workflow

Follow the [shared Blender workflow and MCP setup](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/blender.md).
Use the Blender version pinned by the recipe. Record accepted edits in that
recipe or source. Replay from clean inputs, reimport the actual export and
check [matched views](#visual-comparisons).

## Verification

Follow [local checkout](../README.md#local-checkout) for Python 3.12, uv, Git LFS,
Node 24, npm, `cc` and the isolated raster environment. Run from the repository
root with assertions enabled. Use `uv run` for project Python commands.

Add `--verbose` for individual tests and full command output. The verifier always shows failures and command stderr. Use `pytest -v` for individual AssetKit results.

| When | Gate | Acceptance |
| --- | --- | --- |
| Every change | `uv run python tools/verify.py offline` | [Verifier](../tools/verify.py) runs regressions, lint, types, builds, teaching, recipe, ultrasound, LFS and staging metadata checks. Supports shallow pointer checkouts. |
| Staged changes | `uv run pre-commit run` | [Selected hooks](../.pre-commit-config.yaml) check style, types and hygiene. |
| Alongside offline CI | `uv run pytest src/assetkit/tests` | AssetKit contracts. Restore the archived liver input for full geometry replay. |
| Broad changes with hydrated LFS | `uv run python tools/verify.py payload-integrity` | Offline gate plus SHA-256 and byte counts for every indexed LFS file and staged backup blob, the Workshop and Cardiac texture checks, and a fresh Bio OS handoff with decoded geometry checks. Unresolved pointers and missing staged blobs fail. |
| UFF dental changes | `uv run python tools/verify.py dental` | Separate suite including the actual pinned GLB hash. Use an isolated environment with [UFF requirements](../models/dental_specimens/uff_tomo1b/recipes/requirements-uff.txt). Missing dependencies leave coverage unavailable. |
| Changed recipes, consumers or recovery | Owning recipe and stable entry points | Representative source → export → clean reimport, consumer behavior and changed failure paths. Major refactors and releases need full applicable checks. |

- **Index** · Stage deliberate retirements before verification.
- **Choose the control** · For each proposed gate, name the property, reference, tolerance and decision a failure would block. Run a teaching check on the released asset in the same saved view, pose and pressure state before using it to reject a replacement. For a decimation check, compare the reduced mesh with its own full-resolution fit. A difference from an older fit can guide visual review. Apply a cross-fit limit only when the teaching task defines one.
- **Reuse geometry evidence** · Record the qualified mesh digest, acquisition and pose inputs, and measurement code and settings. Carry the result forward while those inputs match. When only a catalog or visit binding changes, check which mesh and pose that reader actually loads.
- **Delivery** · Exercise affected readers and failure paths during editing. Run required gates on each assembled candidate. After a change, repeat affected checks and final revision gates. Verify delivered bytes, inspect named learner views and record unavailable checks.
- **Limits** · The offline scorecard checks display bindings and source identities. Gallery assembly and serving verify display bytes. Payload checks cover local LFS identity and embedded textures. Geometry, pixels, anatomy, runtime and availability require separate evidence.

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

Read signed snapshots at their original revision. Their relative links may require the original layout or [restored teaching media](../lessons/body-systems/README.md#restore-the-media). Preserve their bytes when updating current navigation.

Keep the review with the [owning package](../src/assetkit/README.md). Use
[promotion](guides/teaching-assessments.md) to bind a teaching decision to the
exact export and task. Pin each image to its artifact and scope review identity
to the affected case or parts. See [metadata-only changes](../reviews/accounting/2026-10-23/README.md).

Record missing structures, limits, failure, cause or hypothesis, fix and retest.
Distinguish technical, visual, clinical, runtime and publication results.
Motion claims require samples of the relevant transform, rig or deformation.

## Visual comparisons

For a flagged teaching view, use the [teaching review scaffold](../packages/review-deck/README.md#teaching-review). Compare the intended relationship with the current learner view before showing variants. Keep the [teaching severity](../.agents/skills/build-review-deck/DESIGN.md#teaching-review), technical findings and acceptance decision separate.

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
| Offline PR CI | Each PR runs the [read-only workflow](../.github/workflows/offline-verification.yml) with offline verification and the separate AssetKit suite. |
| GitHub Pages | [Pages CI](../.github/workflows/pages.yml) builds Guides on PRs using [approved public inputs](../sites/workbench/delivery/README.md#github-pages-from-main). A push or manual run on `main` can deploy the verified tip. Review publication scope before merging. |
| Gallery browser integration | [Gallery browser checks](../sites/anatomy-gallery/README.md#recipes-and-checks) exercise the maintained viewer and teaching surfaces. The [Gallery viewer lock](../sites/anatomy-gallery/viewer.lock.json) pins the shared local Three.js inputs. |
| Ultrasound player runtime | [Package tests](../packages/ultrasound-runtime/README.md) check mesh sections, masks, calipers and probe geometry. The [paired Workbench check](../sites/workbench/README.md#check-both-launchers) compares both regional screens. [Gallery](../sites/anatomy-gallery/README.md#packed-ultrasound-checks) verifies Library exports and figures. |
| Historical runtime evidence | The [archived Firefox run](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/runtime/2026-10-23-software-ci-heart-lymph/README.md) retains its heart and lymph evidence and limits. |
| Missing live viewer access | Mark runtime `unverified`. Medical/dental delivery and authorized merge may proceed when other required checks, reviews, guards and known defects are satisfied. |
| Media transport | [Transport acceptance](../transport/README.md#upload-acceptance) covers reviewed Gallery uploads and exact recovery. |

## Retention

Name the post-review use before keeping a file. Recheck it when replacing a
revision. A catalog entry alone does not require a checkout copy.

| Continuing use | What to keep and how to check it |
| --- | --- |
| Current teaching, qualification or unresolved defect | Keep decisive evidence in a tracked record or verified archive. Bind it to the exact [review](#review-records), export or acquisition. Preserve holds and contrary findings. Verify the surviving task and run `uv run assetkit review check` for affected teaching records. |
| Comparisons and video | Use [scratch](#scratch-workspaces) and [PR artifacts](#contribution-and-delivery). Render MP4s on demand. After verification or delivery remove exports and intermediate encodes. Keep required playback media, originals and decisive motion evidence. Keep restricted media private. |
| Reproducible derivative | Keep the input and recipe. Verify a fresh build against the owner's byte, geometry, motion or pixel contract before dropping the tracked output. Check the package that consumes it. |
| Editable master, replay input or issued download | Follow [storage policy](../transport/README.md#storage-policy). For a collection move, verify recovery and bind the exact member to its owner. Check metadata without local bytes, then restore and exercise the consuming recipe or download. |
| Closed trial | Record the question, dated result, limits, reason for retirement and original revision with the owner. For a local archive, record its location, digest and byte count and verify a restore. For historical LFS recovery, verify a fresh fetch against the recorded digests. Preserve unique private inputs and required rollback copies independently. |

Beta compatibility is a low priority. After checking readers below, retire the
superseded asset together with its dedicated viewer, aliases, validation lists,
tests and policy exemptions. Keep shared checks and stable paths used by active
readers. Check live delivery before retiring an externally used address.

- **Audit dumps** · Keep a deterministic audit generator, a compact decision/summary ledger (counts, denominators, dispositions and open gaps), and the SHA-256 and byte count of the full report in Git. Do not commit multi-megabyte deterministically reproducible JSON or scene-occurrence dumps to plain Git (roughly >0.5 MB) unless a named offline consumer requires those raw bytes without replay; keep the raw dump under ignored `.artifacts/<outcome>/` (or an archived/LFS bundle when independent retention is required).
- **Ultrasound** · Use the [regional selection and benchmark](ultrasound/README.md) for new changes. Keep historical checks with their recorded inputs.

Run `uv run python tools/verify.py retained PATH [PATH ...]` from the repository root
to trace exact repository-relative paths. The report includes AssetKit's indexed
3D dependencies and adoptions, registered exports, inspection pairs, package
manifest members, compressed projection inputs, Worked module sources, README
references, accepted teaching and comparison evidence,
delivery declarations, the known recipe graph, licenses,
open work items and recovery records. It reads the current checkout.
A registered export identifies its owner. Check actual use separately.
External consumers, deployed routes, dynamic lookups and current archive
availability need separate evidence before retirement. Check package globs,
discovery, links and symlink targets. Repair surviving readers and narrow any
claims that lose their evidence. Stage removals before the [verification gates](#verification).

### Periodic cleanup

Run a short audit after a release, when a replacement lands, or when a
routine change needs edits to obsolete tools. Start with a named commit,
open PRs and worktrees. Keep the first pass read-only.

1. **Choose the obligation to end.** Name the last user, the replacement or
   capability lost, and the reason to retire it now. Prefer removing a workflow
   and its dedicated adapters, checks and instructions together. Rank fewer
   supported features and historical workflows ahead of file count and bytes.
2. **Trace one real use.** Run the [retention lookup](#retention), then check
   package-relative paths, imports, generated names, hashes, archived inputs
   and public bookmarks. A missing hit is inconclusive. A declaration can name
   the owner without proving demand. Keep active benchmarks, contrary findings,
   private inputs, credits and exact review bindings.
3. **Prove the cut.** Apply the retention table above. Test the remaining
   consumer from a checkout without the retired files and exercise failure
   or recovery. Check the combined tree when several PRs touch the same reader.
4. **Show the decision.** Give each independently reversible change its own PR.
   Lead its artifact with the old experience, why it can go and what still works.
   Show an authorized screenshot, replay or concrete example. Label historical
   evidence and current reruns separately. Put original links, hashes, checks
   and limits below the explanation. Keep required recovery independent of the PR.
5. **Close or stop.** Follow [delivery](#contribution-and-delivery). Verify the
   merged tree and clean only proved, owned scratch and merged branches.
   Reconcile Gallery links, downloads and release records after the batch.
   Stop when the next cut mostly moves bytes or needs more compatibility
   machinery than it removes.

A useful starting request is “Audit one obsolete workflow against current
main. Show the old experience, remaining readers, recovery and proposed cut.
Wait for approval before editing.” Expand scope only when it earns its cost.

### Scratch workspaces

Follow [shared artifact practice](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/artifacts.md).
Use fresh ignored `.artifacts/<outcome>/` directories. Record why an isolated checkout
is needed and when to retire it. Reuse a Gallery seal only for identical inputs
and selections. Record the manifest digest. Rebuild for independent checks.

Run `uv run python tools/cleanup_local.py --top 15` for a read-only review of
`.artifacts/` and Gallery’s `.local/`. Use `--json` for all references.
The audit flags recorded paths, symlinks, Git checkouts and reserved directories.
Age follows the newest entry. Hard links count once. Shared blocks and open
files can reduce actual savings.

Before deletion, check other readers, running previews and link targets.
Remove obsolete test pointers and reproducible builds without archiving them.
Keep [rollback inputs](../transport/README.md#artifact-backups) and verify
a fresh restore before consolidating historical releases. Recheck holds within 30 days.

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
