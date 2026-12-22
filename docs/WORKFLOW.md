# Architecture and workflow

## Ownership

### Target layout

| Owner | Scope |
| --- | --- |
| [models](../models/) | Individual 3D assets with editable inputs, purposeful exports and asset-owned recipes. |
| [assemblies](../assemblies/) | Multi-asset compositions and registration. |
| [body](../body/), [heart](../heart/) | Imported atlas packages, coordinate frames and stable public export paths. Package-level pruning can proceed with reader and recovery checks. A major move to `atlases/` is [deferred outside the gallery campaign](../records/work-items/items/AG-ATL-001-rehome-imported-atlases.md). |
| [diagrams](../diagrams/) | Reusable illustrations with their editable sources, generators, exports and checks. |
| [lessons](../lessons/) | Authored teaching sequences and interactions, including plates made for a single lesson. Reference shared diagrams and exact asset revisions from their packages. Body Systems owns its maintained display export here. |
| [experiments](../experiments/) | Bounded trials with their replay, retained results and limits. |
| [reviews](../reviews/) | Findings, unresolved defects and exact evidence, including historical and rejected witnesses. |
| [sources](../sources/) | Shared inputs, acquisition records, licenses and unique recovery material. [Import records](../sources/imports/) hold the immutable import records and current-file exceptions. Single-use authored inputs live with their packages. |
| [docs](../docs/) | Product requirements, shared guides and repository policy. |
| [records](../records/) | Campaigns and work items with scope, acceptance and delivery evidence. |
| [sites](../sites/) | Anatomy Gallery source in `sites/anatomy-gallery/` and the local [Ultrasound Workbench](../sites/workbench/README.md). Keep report and replay tooling with its maintained collection or historical package. Publishing checkouts and inline media payloads stay ignored. |
| [packages/ultrasound-runtime](../packages/ultrasound-runtime/) | Shared ultrasound browser files, Node 24 slicer tests, and chapter inventory runners. Assembly keeps delivered routes and case-owned payloads at their established paths. |
| [tests](../tests/), [.github/workflows](../.github/workflows/) | Regression suites and pinned executable fixtures. Gallery browser checks live with the Site. Workflows own hosted invocation and guards. |
| [src/med_assets](../src/med_assets/) | Shared artifact, teaching and recipe contracts used by repository commands. The [ultrasound package](../src/med_assets/ultrasound/) owns Worked catalog I/O, publication rules and review validation. |
| [tools](../tools/) | Repository-wide commands, including the offline verifier. Package-specific parameters and replay stay with their owners. |
| [transport](../transport/) | Content-addressed delivery, manifests and recovery policy. [Transport tools](../transport/tools/) hold fetch, upload, backup and restore implementations. Keep an old command path where an external consumer requires it. |

- **Discovery** · Use [AssetKit](../src/assetkit/README.md) to find reusable 3D assets, inspect package-owned revisions, and trace declared dependencies. Follow the export README and linked review for recipe and evidence details. Lesson and illustration owners maintain their own records.
- **Variants** · Keep exports with a named use, replay dependency or unique evidence. Preserve snapshot layout where replay depends on it.
- **Path stability** · Keep identity-bearing package roots stable so import checksums, AssetKit pins, delivery indexes and receipts stay valid. The [terminal-airspace move](architecture/location-independent-packages-spec.md#terminal-airspace-package-move) preserves its issued paths. The [v2 cutover](architecture/location-independent-packages-spec.md#repository-wide-migration) also qualifies the three consolidated families, cardiac exterior revisions and the s1233 spleen move. Agree on the mapping and verify live readers, archive restore, storage policy and exact delivery before qualifying another move. The [atlas decision](../records/work-items/items/AG-ATL-001-rehome-imported-atlases.md) owns its separate acceptance criteria. Use [R2 collection archives](../transport/README.md#storage-policy) to reduce cold binary weight.

## Maintaining an asset

| Change | Edit | Verify the result |
| --- | --- | --- |
| Rebuild an export or lesson plate | Start with the package README and its recipe. Keep the selected inputs, camera, tolerances and export identity there. Use the existing [portable](../tools/rebuild_asset.py) or [Blender](../tools/rebuild_mesh.py) rebuild command when it supports the operation. | Replay into a fresh directory. Compare exact output bytes or the package’s declared geometry, motion or pixel tolerances. The [dependency check](../tools/verify_recipe_dependencies.py) follows the maintained recipe inputs. |
| Accept a reviewed teaching task | Put the observation and evidence with the exact export. Preview and apply the [promotion](guides/teaching-assessments.md) to select a starting file or retain an alternative. | `uv run assetkit review check` resolves every accepted export/task and compares the generated register and scorecard. |
| Make the revision available in Gallery | Declare the package, revision route, rights and teaching evidence in the [Gallery release inputs](gallery/asset-library.md#making-a-release-selection). The compiler assembles the Library, studies and resources for the selected release. | [Build the local release](../sites/anatomy-gallery/README.md#restore-and-build-locally) and check its model, evidence and behavior. Public download and upload admission have their own [transport acceptance](../transport/README.md#upload-acceptance). |
| Restore or retire a file | Check its known readers with `uv run python tools/verify.py retained PATH`. For archived members, use the [collection restore command](../transport/README.md#restore-an-archived-collection). | Verify the restored bytes, or migrate the remaining readers and exercise them. The [retention policy](#retention) covers public URLs, source records and unique evidence. |

The [artifact module](../src/med_assets/artifacts.py) owns path checks and file identity. Metadata checks can use an LFS pointer. Delivery and restore verify the actual bytes. [Display derivatives](../sources/display-derivatives.json) bind an output to its source, recipe and expected identity.

Keep recipe parameters and exact input and output identities in the owner’s
ledger. When two owners use the same algorithm, keep a small entry point in
each recipe and give one shared implementation the common verification and
replay logic. The [maternal mesh runner](../src/med_assets/ultrasound/maternal_mesh.py)
uses this pattern for the early gestational rim and first-trimester maternal
bladder. Their ledgers pin the shared runner and their owner records pin the
entry points. Replay each recipe in a fresh directory to verify its approved
result and record the environment used for any scientific dependencies.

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

Use the [revision and editable master rules](guides/collection-maintenance.md#revisions-and-editable-masters) when selecting a release. Preserve editable inputs, replay instructions, attribution and the exact exports consumers use. A backup counts as recoverable after a verified restore. [Artifact backup procedure](../transport/README.md#artifact-backups)

The [collection maintenance guide](guides/collection-maintenance.md) covers maintained model revisions, on-demand editable masters and experiments that retire from public teaching.

## Asset admission

Build toward a shared **universal atlas** of modular **base assets** ([ADR 0003](adr/0003-universal-atlas-base-and-reuse.md)): reuse base assets and their **named parts** unmodified by default, apply a parametric **pose** only when the teaching goal requires a posture difference, and reserve stored **geometry variants** for anatomical or pathological differences that a pose cannot express (swapping only the differing part rather than cloning the whole base). Migrate active readers to canonical replacements and retire superseded baked meshes rather than adding byte-reconstruction shims.

| Decision | Evidence in the issue or owning package |
| --- | --- |
| Teaching goal | Audience, task and observable learner outcome. |
| New asset or variant | Closest universal-atlas base asset IDs and matched views or measurements. Show why Tier 1 unmodified reuse and Tier 2 pose adaptation fall short or break a named use. |
| Maintenance | Expected improvement, owner, storage and review cost. For replacements, affected consumers, migration and retained recovery material. |

| Deliverable | Acceptance evidence |
| --- | --- |
| Every asset | Editable source or identified inputs, exact export, replay and [credits and terms](#import-and-source-integrity). Cite anatomical claims. Label inferred features, schematics and generated concepts. |
| 3D assembly | Units, axes, laterality, frame or transforms, and authored joins. Clean reimport shows parts alone and together. Claimed routes have visible junctions and traceable continuity. Disclose unresolved gaps, collisions and occlusion. Limit continuity claims accordingly. |
| Related 3D views | Consistent materials, matched-scale isometric and straight orthographic views by default, and sections or alternate angles for hidden relationships. [Visual comparisons](#visual-comparisons). |
| Diagram or lesson | Required relationship visible in the diagram or learner action demonstrated in the running lesson. |

- **Delivery evidence** · Link the admission decision, evidence, applicable checks and scoped review results in the handoff or PR.
- **Ultrasound acquisitions** · Use the [sweep and tour modeling standard](gallery/use-cases/ultrasound-anatomy.md#3d-modeling-standard-for-sweeps-and-tours) when choosing or changing scan anatomy. It defines the acquisition-specific evidence to use with the shared rubric.
- **Authorization** · Deletion, publication and merge require their own authority.

## Blender workflow

| Work | Use |
| --- | --- |
| Explore a cutaway, pose, camera angle or material when the next edit depends on what you see | **Blender MCP.** Open a scratch scene, change one variable at a time and inspect matched views. Read exact Blender coordinates when a rounded scene summary hides millimetre-scale differences. |
| Apply known edits, sweep predefined settings, build exports or verify the result | **Headless Blender.** Use the owning recipe. Batch known previews in one process when practical. On this Mac, request command-specific approval to run the first headless invocation outside the command sandbox. |

Carry an accepted live edit into the owning recipe or editable source. Replay from clean inputs, reimport the generated GLB and review the actual export using the [applicable checks](#verification) and [matched views](#visual-comparisons). Use this workflow's visual review guidance by default. Consider installing the credited `lookdev` and `qa-review` skills individually if the same review steps recur across projects.

### Local Blender MCP setup

The default setup includes the MCP server and Blender add-on. The tested pair is Blender 5.2.3 with [MCP for Blender 2.3.1](https://pypi.org/project/mcp-for-blender/2.3.1/). Use the version named by the owning recipe for headless replay. If `codex mcp get blender` already shows the server, start with step 3.

1. With `uv` installed, install the pinned server and its matching Blender add-on. The last command prints the absolute path to use in Codex.

   ```sh
   uv tool install mcp-for-blender==2.3.1
   blender_mcp="$(uv tool dir --bin)/mcp-for-blender"
   "$blender_mcp" install-addon
   printf '%s\n' "$blender_mcp"
   ```

2. In Codex Settings → MCP servers, add a **STDIO** server named `blender`. Use the absolute executable path and set `BLENDER_HOST=localhost`, `BLENDER_MCP_SAFE_MODE=1` and `DISABLE_TELEMETRY=true` in its environment. For manual configuration, add only the Blender entry to the [Codex MCP configuration](https://developers.openai.com/codex/mcp).
3. Open Blender and enable **Interface: MCP for Blender** under Preferences → Add-ons. In the 3D Viewport sidebar, open **MCP for Blender** and check that the server is running on localhost. Use **Start MCP Server** if needed.
4. Open a fresh Codex chat and ask it to inspect the scratch scene and return a preview. Successful setup returns the scene objects and an image. If discovery works but inspection fails, check that Blender is open and that the sidebar listener is running.

## Verification

**Runtime** · Use `uv` with Python 3.12 (pinned in `.python-version` and `pyproject.toml`), Git, Node.js 24 with npm and a C11 compiler available as `cc`. Follow [local checkout](../README.md#local-checkout) to install the locked workspaces and prepare the isolated raster environment before running offline. Invoke maintained Python commands through `uv run` to import the installed `med_assets` and `assetkit` packages. Run verification with assertions enabled. Use the owning replay instructions for Blender and frozen reconstructions.

| When | Gate | Acceptance |
| --- | --- | --- |
| Every change | `uv run python tools/verify.py offline` | Active Python regressions, Gallery and review deck Node suites, generated Workbench contracts, viewer type check and build, native raster tests, Ruff and ty checks for the [maintained Python sources](../pyproject.toml) including Workbench, qualification and the volume builder, the maintained recipe graph, accepted teaching assessments and generated register and scorecard, Wave 5A sweep metadata against its lock, and indexed LFS identities, policy and backup-stage ledger metadata. Runs in a shallow LFS-pointer checkout. |
| Python style, lint & types | `uv run pre-commit run` (`ruff` + `ty` + hygiene hooks) | Enforces formatting, imports, lint, and static type checks defined in `pyproject.toml` and `.pre-commit-config.yaml`. |
| AssetKit tests | `uv run pytest src/assetkit/tests` | Offline CI runs these alongside the repository gate. Liver verifies the exact dependency, build plan and grid. Cardiac Atlas verifies linked exports, accepted assessments, and provisional adoptions. Both checks support LFS pointers. |
| Broad changes with hydrated LFS | `uv run python tools/verify.py payload-integrity` | Offline gate plus SHA-256 and byte counts for every indexed LFS file and staged backup blob, and the Workshop and Cardiac texture checks. Unresolved pointers and missing staged blobs fail. |
| UFF dental changes | `uv run python tools/verify.py dental` | Separate suite including the actual pinned GLB hash. Use an isolated environment with [UFF requirements](../models/dental_specimens/uff_tomo1b/recipes/requirements-uff.txt). Missing dependencies leave coverage unavailable. |
| Changed recipes, consumers or recovery | Owning recipe and stable entry points | Representative source → export → clean reimport, consumer behavior and changed failure paths. Major refactors and releases need full applicable checks. |

- **Index** · Stage deliberate retirements before checks. [Verifier](../tools/verify.py) owns suite discovery, selection and failure rules.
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

- **Owner** · Use the owning [AssetKit package record](../src/assetkit/README.md), review and recipe. Historical October receipts remain with their packages.
- **Accepted teaching** · Use the [promotion workflow](guides/teaching-assessments.md) to bind an exact owner review to a maintained selection or retained alternative.
- **Evidence** · Use immutable review identity and exact artifact/evidence bindings. Bind each comparison image to its actual artifact, and bind an asset's review currency to its own delivered artifact (or scoped case/part inputs) rather than a family-wide monolith hash so parallel changes to unrelated siblings do not invalidate current assessments. Record gate scope, missing structures, limits and remaining checks.
- **Metadata-only exports** · [Shared replay, patches and exact reviews](../reviews/accounting/2026-10-23/README.md).
- **Failures** · Record observed failure, cause or labeled hypothesis, fix, retest and lesson.
- **Claims** · Technical, visual, anatomical/clinical, runtime and publication status are independent. Reference screening has its own scope. Motion claims need sampled transform, rig or deformation evidence for the claimed behavior.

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
| Gallery browser integration | [Gallery browser checks](../sites/anatomy-gallery/README.md#recipes-and-checks) exercise the maintained viewer and teaching surfaces. The [Gallery viewer lock](../sites/anatomy-gallery/viewer.lock.json) pins the shared local Three.js inputs. |
| Ultrasound player runtime | [Package tests](../packages/ultrasound-runtime/README.md) check the slicer and B-mode renderer. Gallery and Workbench browser checks cover assembled playback, including runtime imports and visit-owned scripts. |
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
- **Ultrasound** · Use the [Wave 5 review workspace and packed checks](ultrasound/wave-5-plan.md) for isolated replays.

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

Keep one ignored `.artifacts/<outcome>/` workspace per campaign outcome. Record its owner, purpose and retirement date in the campaign or local handoff. Put disposable builds and renders in fresh subdirectories. Keep intermediate outputs local. Reuse the pinned checkout and installed dependencies. For an isolated checkout or a destructive negative test, record why it needs a separate workspace and when to retire it.

Reuse a verified Gallery seal when the selection and all build inputs match. Rebuild when those inputs change or when an independent clean rebuild is itself the check. Record the resulting manifest identity.

At closeout, verify the inputs and replay path, then check current readers, running previews and symlink targets. A pointer left by a completed test does not establish a current use. Remove obsolete pointers with their targets and check the retained workflows.

Delete superseded reproducible builds, caches and trial outputs outright. Do not compress them, create recovery inventories or keep restore scripts solely for them. Record the lesson in the owning closeout. Keep the active version and only the unique sources, evidence, controls or rollback material needed for a named use. Protect required recovery data under the [backup policy](../transport/README.md#artifact-backups). Review exceptions within 30 days and record the next review date for any extension.

## Contribution and delivery

Use a [campaign record](../records/campaigns/anatomy-gallery-consolidation.md) for work spanning sessions. Keep scope, open questions and the next decision there. The [backlog](../records/work-items/backlog.md) points to open work. Link external issues and PRs where relevant. GitHub owns their status.

Write one concise closeout per outcome in its owning record. State the decision, the lesson for the next attempt, the decisive evidence and the remaining limits. Link the tested revision, input and output identities, replay command and recovery location where needed. Record which artifacts retired and why any alternatives remain. Reuse existing evidence and link to the closeout from other records.

Fold completed items into their campaign once their IDs, decisions and evidence are preserved and readers have moved. Keep standalone records that assessments or dependencies still need. Move lasting rules to the owning guide.

| Outcome | Evidence |
| --- | --- |
| Bounded scope | Check open PRs before broad changes. Record the problem, impact, evidence, acceptance and scope in the work item or issue. A self-contained small fix may use its handoff or PR. |
| Reviewable change | Use a scoped commit on the current branch for local Mac development. Follow the shared GitHub guide for cloud and remote work. Link open work and record the exact tested revision, checks, results and limits. For large or generated files include source, consumers and retention. |
| Accepted delivery | Meet the applicable gates and obtain any required merge or publication authorization. Verify publication through the affected entry points and apply the transport acceptance for asset uploads. Close issues on accepted outcomes or explicit retirement. |
| Paused or blocked | Recoverable branch/commit, missing input or decision and next action. Preserve unrelated and paused work. |

[Shared GitHub delivery guide](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/github.md) · [Shared artifact practices](https://github.com/qianyizhang/repo-kit/blob/main/user/practices/artifacts.md)
