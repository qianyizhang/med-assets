# AssetKit design

AssetKit lets authors rebuild, verify and reuse 3D exports. A lesson can change its sequence without changing the identity of its geometry.

## Asset development and delivery

| Module | Responsibility |
| --- | --- |
| [Registry](registry.py) and [vocabulary](vocab.py) | Package-owned asset identity, revisions, exports, named parts, source identity and spatial frames. Concepts support discovery across scales. They can describe a small part of a larger export or a separately maintained asset. |
| [Build](build.py) and [blobs](blobs.py) | Plan and run package recipes. Inspect mesh statistics and distinguish declared identity, matching LFS pointers, and verified local bytes. Recipes and rebuild tolerances live with the package. |
| [Delivery](delivery.py) | Resolve exact 3D inputs, trace indexed dependencies, and estimate delivery cost. Candidate discovery and declared bundles support planning. Runtime callers need verified bytes and valid selectors for the inputs they load. |
| [Curation](curation.py) | Read task-scoped assessments from their owners. The [promotion workflow](../../docs/guides/teaching-assessments.md) records accepted assessments and teaching selections and generates the teaching register. Gallery owns Library recommendations and routes. The ultrasound workbench owns its mesh and acquisition-recipe reviews. Qualifications and adoptions are explicit decisions. Transport owns admission, transfer, and recovery. AssetKit projections inform those owners. |
| [Workspace](workspace.py) and [CLI](cli.py) | Present one interface for cross-module queries. Typed [models](models.py) carry structured results across the Python and JSON interfaces. |

One maintained revision can produce several exports for different viewers. Split an exterior and internal anatomy when they have different load patterns. Keep them in a shared frame where a viewer composes them. Bundle files that are routinely loaded together when the combined bytes and decoding cost fit the viewer. Treat size, triangle, and utilization thresholds as prompts to check the actual use. Report declared load cost separately from measured runtime. Promote a part to its own asset when it gains an independent recipe, owner, or release cycle.

Keep source identity, frame, units, laterality, derivation, and reuse rights with the package. Multi-source assemblies can carry part-level provenance and explicit transforms. An illustrative placement and a spatial registration support different claims. Resolve candidates using their recorded selector and frame evidence. Keep an observation about exact bytes separate from a decision that those bytes are suitable for a named use. Record decisions when there is a claim to support.

## Record contract

**Identity.** Use three lowercase ASCII kebab-case segments, `<domain>:<lineage-or-subject>:<slug>` (domains: `anatomy`, `assembly`, `prop`, `rig`). Bind each revision/export ID to exact SHA-256, byte count, evidenced part selectors and a locator. Active package declarations require explicit schema version 2. Exports use a package-relative `localPath`, an immutable recovery locator, or both. Keep the source, license, and recipe or replay reference with the package.

**Coordinates.** Declare the convention of the stored coordinates for every revision and export, with units and axes where known. Preserve source/subject identity separately. Compatibility for placement requires the expected frame or an evidenced source-to-target transform for that use.

| Controlled convention | Evidence required by the consumer |
| --- | --- |
| `glb-y-up-m` | The file uses a right-handed, Y-up convention in metres. Establish patient axes, origin, scale, and placement from package evidence before combining different sources. |
| `voxel-index` | Vertices are voxel indices. Bind case, grid shape, and the complete `rasMmFromVoxel` affine. Applying the affine once yields RAS millimetres. |
| `authored-sweep` | Use `scene-unit`, right-handed RAS axes, a case ID and explicit `millimetresPerUnit`. Name the sweep when the placement is tied to a particular acquisition. Keep the source and license separate from the placement convention. |
| `packed-mesh-mm` | A packed `.mesh` stores one whole part in millimetres. Declare handedness and the three positive axis directions in X, Y, Z order. Cite the source frame and verify the placement transform for each use. |
| `blender-z-up-m` | Use for metre-valued Blender authoring coordinates. |
| `blender-z-up-bu` | Stored coordinates are Blender units (`BU`). Record the conversion to GLB world metres in `blenderToGlb`. For the standard export, its three axes give GLB X, Y and Z as `(+X, +Z, −Y)` of the scene, multiplied once by `metresPerUnit`. The resulting GLB declares its own `glb-y-up-m` frame. |
| `tool-probe-m` | A probe's owner defines its footprint origin, beam and marker axes, dimensions, and placement transform. |
| `anatomy-local-mm` | Decoded millimetre coordinates of a teaching assembly. Identify handedness, axes, subject and the native-to-display transform. |
| `molecular-local` | Preserve the deposited or derived local axes. State decoded units in angstroms or nm. Use `per-part` only for a documented mixed-unit set with an explicit decoder per part. |
| `illustrative-local` | A schematic surface or generator in scene units with declared axes. No physical registration follows from its appearance. |
| `unverified-frame` | Name the missing frame evidence in `unresolved`. Provisional registration may proceed. Consumers requiring spatial placement must reject the handoff. |

## Safeguards for package changes

- **Register from evidence.** Give a maintained lineage a stable identity in its owning package. Start new revisions as drafts and adoptions as provisional. Keep unknown sources, rights, frames, selectors, and uses explicit. A folder, matching name, or exact selector can help locate a candidate. Qualification requires its own decision.
- **Verify the scope of each decision.** An adoption pins the consumer, revision, export identity, and any required parts. Qualify a named task or scope using evidence bound to the exact export and relevant parts or use. Check hydrated evidence against its recorded digest. Keep an accepted assessment, a qualification decision, an adoption, and a Gallery selection independently visible. The [Cardiac Atlas](../../heart/Cardiac_Atlas_Animated/asset.record.json) records two accepted teaching assessments with provisional adoptions and links to their retained evidence.
- **Review before applying.** Show the owning record, intent, before and after pins, affected readers, and required checks. Preserve existing revision and evidence bindings when introducing a changed export. The [sync command](README.md#register-a-package) binds its plan to the exact record and observed package inputs, including the maintained portable recipe's source and output pins. Apply rechecks the inputs, writes the complete record atomically, and treats an exact already-applied result as a no-op.
- **Trace retirement through the owners.** Use [the retention check](../../docs/WORKFLOW.md#retention) to identify indexed readers, then check external and dynamic references where applicable. Record a disposition for each known reader and verify any required recovery copy. Gallery controls public selections and routes. Transport controls transfer, admission, and recovery.

### Moving a package

Preserve [export identity](../../docs/adr/0001-decouple-asset-identity-from-git-paths.md), consumer pins, placement, signed reviews and issued aliases. A geometry change needs a new revision and an adoption decision. [Discovery](discovery.py) works without Git or delivery catalogs. [Resolution](registry.py) checks declarations. [Artifact checks](../med_assets/artifacts.py) verify payload bytes when a reader opens them.

1. Record the starting revision, mapping and readers. Preserve [atlas roots and import identities](../../docs/WORKFLOW.md#ownership). Update storage rules, texture pins and recovery locators without renaming issued archive members.
2. With the old directory absent, exercise [discovery and resolution](tests/test_location_independent_packages.py) with and without Git. Check ownership, frames, provenance and pins. Reject ambiguous owners, unresolved inputs, unsafe paths and mismatches.
3. Restore and rebuild in fresh directories. Verify task bindings, restricted and unavailable downloads and [Gallery admission](tests/test_gallery_admission.py). Keep the [isolated compiler](../../tests/test_model_survey_framework.py) independent of AssetKit. For parity, compare the finished manifest, HTML and every pack. Replay frozen readers at their recorded revision.

The [v2 cutover and terminal-airspace move](https://github.com/qianyizhang/med-assets/blob/5ebb90fdba692284f3dfde589eacae10d84030eb/docs/architecture/location-independent-packages-spec.md#repository-wide-migration) record the original mappings, converter revisions, evidence and byte comparisons. Use the issuing checkout for v1 records.

## Decisions

### Keep AssetKit focused on reusable 3D work

The asset team needs stable revisions and reproducible geometry. Lesson authors need quick changes to sequence, motion, and media. AssetKit owns the lifecycle of reusable 3D outputs, including multi-part anatomy, independent rigs, and shared instrument geometry. Existing lesson tooling owns probe motion, imaging fields, simulation, chapter order, annotations, and comparison choices. Reusable diagrams stay with their illustration packages. Acquired media stays with its source records. Evidence can link to media when an asset review depends on it.

A shared lesson schema would make more lesson state searchable and would tie routine authoring changes to AssetKit. Keep lessons with their current builder and player. Revisit shared lesson tooling when another maintained workflow demonstrably needs the same behavior.

### Read 3D dependencies from the owning lesson configuration

Asset authors need to find who uses an export. A downstream consumer declares the asset ID, revision, export ID, and any selected parts where it already configures the scene. Resolve those fields against the package's canonical export identity and verify expected bytes before loading them. Preserve the digest with a published or frozen use through its existing delivery record.

An AssetKit reader can derive indexed uses from those declarations. Report unresolved inputs and coverage limits. A duplicate consumer manifest would make indexing uniform and add a second edit for every dependency change. A derived use records a dependency. Scoped qualification remains an independent decision. Existing consumer manifests can still be read during migration. The pilot adds its reference to the owning sweep config.

For Guides, the selected installation is private and the learner build strips acquisition metadata. Generate [portable bindings](../../reviews/ultrasound/README.md#trace-guides-inputs) at selection time. Read the same bindings in CI and locally. Resolve the transitive recipe graph from package records. A byte match can establish the identity of a registered source or a packed surface, depending on which field contained it. Preserve the role in both cases.

[Library facets](portfolio.py) extend teaching-register anatomy with [explicit memberships](../../reviews/asset-anatomy.json) for additional assets and cross-system uses. The presentation can group the same keys by product, lifecycle or anatomy. An assessment keeps its exact task and owner. Workbench review metadata participates in the similarity decision fingerprint, while a repeated case prompt alone supplies no surface evidence.

For a voxel scene, require the expected subject, grid shape and voxel-to-RAS transform. A missing or incompatible grid blocks placement. The [liver track](../../experiments/ultrasound-sweep/abdomen-tracks.json) selects the surface for the [builder](../../experiments/ultrasound-sweep/build_abdomen.py). The sweep owns the scan, overlay and separately credited comparison. The [pilot results](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/assetkit-migration.md#wave-0) and [original acceptance criteria](https://github.com/qianyizhang/med-assets/blob/5ebb90fdba692284f3dfde589eacae10d84030eb/src/assetkit/PRD.md#acceptance-checks-for-the-integration) describe the historical frame 12 check. The [metadata fixture](pilot/README.md) uses synthetic identities.

### Retain exact outputs for a named use

Track recipes, source identities and rights records. Keep canonical editable inputs and exports needed by maintained readers in Git LFS or a verified recovery collection. Generate routine scan frames, overlays, previews, and delivery inventories in the owning build output. A published lesson, active review, or recovery obligation can require exact bytes. Keep those bytes through the existing delivery, evidence, or archive process and verify the identity on replay or restore.

Runtime transfer, hydrated checkout size, and retained object size answer different questions. Measure each against a named workload or inventory. Keeping every generated version would simplify exact replay and compound storage. Keeping only recipes would lose outputs whose exact bytes cannot be reproduced.

See the repository [ownership and verification rules](../../docs/WORKFLOW.md), [retention policy](../../docs/WORKFLOW.md#retention), and [transport contracts](../../transport/README.md).
