# med-assets glossary

[AssetKit](src/assetkit/README.md) resolves reusable exports and their consumers. The [local library](sites/assetkit/README.md) shows package records and dependencies, including provisional uses such as the [Bio OS handoff](lessons/bio-os/README.md). The public [Asset Library](docs/gallery/asset-library.md) lists the revisions Gallery has selected for visitors.

Use the [AssetKit glossary](src/assetkit/GLOSSARY.md) for [revision status and defaults](src/assetkit/GLOSSARY.md#lifecycle), [export keys and byte pins](src/assetkit/GLOSSARY.md#identity), [consumer dependencies](src/assetkit/GLOSSARY.md#dependencies) and [review decisions](src/assetkit/GLOSSARY.md#review-and-selection).

For offline comparisons and private triage, use the [review deck glossary](.agents/skills/build-review-deck/GLOSSARY.md). Deck notes and marks stay separate from Workbench qualification decisions.

## Gallery and surfaces

**Anatomy Gallery** is the unified public teaching-asset Site. A **Gallery destination**, also called a **surface**, is a place within it. **Model Survey** is the dated catalogue imported by Anatomy Gallery. Use the [frozen v10 rehearsal](sites/anatomy-gallery/README.md#replay-frozen-v10) to inspect the historical catalog. The former Archive surface is retired.

| Canonical term | Meaning |
| --- | --- |
| Universal atlas | The repository’s shared library of **base assets** in documented anatomical frames, reused directly or composed and adapted for specific teaching cases. See [ADR 0003](docs/adr/0003-universal-atlas-base-and-reuse.md). |
| Base asset | A canonical reusable asset in the **universal atlas** kept in its neutral state. It may provide a superset of regional extent or modular **named parts** (including open or swappable regions) so consumers show, hide, pose or swap parts without cloning the whole asset. |
| Asset | An independently reusable work, such as a model, assembly, diagram or generator. Several use cases can use the same asset. |
| Asset Library | The Gallery’s curated index of publicly listable, reusable assets. An **asset page** brings together one asset’s revisions, parts, capabilities, uses and available exports. |
| Use Cases | Gallery destination for authored teaching experiences. A **use case** is a learner question addressed by an authored experience. A **collection** groups related use cases. A **lesson stop** is one step within a use case. |
| Maintained teaching collection | A collection whose learner activities, asset bindings and supporting evidence have ongoing maintenance. |
| Teaching | The learner’s view of a use case, such as a system assembly, diagram or ultrasound sweep presented for a particular question. |
| Development | The author’s view of the same use case. It connects a stop or keyframe to the exact assets and parts involved, open questions and evidence for decisions. |
| Compare | Gallery tool for inspecting differences. A **comparison session** explores a question. A **saved review** records a dated finding with its exact inputs, decisive evidence and limits. |
| 3D Stage | Gallery tool for composing, inspecting, saving and exporting a 3D scene. |
| Asset lineage | The source and revision history of one asset. |
| Family | A grouping of related asset lineages for discovery. |
| Named part | A selectable anatomical structure or modular component within an asset lineage, identified by its source name or a documented mapping, that can be shown, hidden, posed or swapped independently. |
| Geometry variant | A distinct stored shape of a **named part** or asset at physical scale, used when a teaching goal requires different anatomy, subject fit or pathology that a **pose** cannot express. One revision can supply several variants. |
| Delivered mesh file | A payload containing indexed geometry. One file can serve many teaching uses. |
| Byte hash | A digest that identifies the exact contents of a file. |
| Loadable package | A file or group of files requested together by the viewer. |
| Teaching use | A binding of an exact asset revision or named part to a use case or lesson stop. The binding records provenance and the scope of any assessment. |
| Asset revision | An identified iteration within an asset lineage. Use **asset revision** where an older label says **edition** for the same iteration. |
| Recommended | The revision route Gallery selects for a family. It can differ from the [package default](src/assetkit/GLOSSARY.md#lifecycle) and the [collection’s teaching selection](src/assetkit/GLOSSARY.md#review-and-selection). See [Gallery selection rules](docs/gallery/asset-library.md#making-a-release-selection). |
| Export | A specific representation of an asset revision. |
| Asset release | A revision issued for consumers of the asset. Its semantic version describes compatibility with earlier releases of that asset. |
| Teaching assessment | Four [rubric scores](docs/guides/asset-quality.md#reading-a-library-rating) for a named learner task on an exact export. See [acceptance, exemptions and qualification](src/assetkit/GLOSSARY.md#review-and-selection). |
| Collection teaching check | An action reviewed in its delivered lesson view or scene. The collection reports which required actions pass and which remain blocked. |
| 3D scene | One or more asset revisions composed for interactive display, including their placement, visible parts and appearance. |
| Scene preset | A saved, versioned configuration that reopens a scene in its intended view and state. Its persistent link identifies that preset revision. |
| Poster | A still image representing a view. A Stage-exported poster identifies the scene preset that produced it. |

### Asset similarity

Use [AssetKit’s similarity definitions](src/assetkit/GLOSSARY.md#similarity) to distinguish file identity, geometry and shared source. The [similarity review guide](reviews/asset-similarity/README.md#choose-a-maintenance-strategy) covers the maintenance decision.

## Storage, delivery and recovery

| Canonical term | Meaning |
| --- | --- |
| Release packaging | Build a versioned distribution and verify that its reader can reconstruct the selected assets. |
| Release publication | Make an approved distribution available on a named target. **Gallery publication** updates Anatomy Gallery. **Pages publication** deploys static files to GitHub Pages. |
| Mirror publication | Copy selected public Object Library files to the public distribution mirror and verify the resulting URLs. This optional step leaves site deployment and backup separate. |
| Object Library | The public Site (`r2-object-library.landy123007.chatgpt.site`) holding immutable collection archives, standalone Gallery backups and the authoritative staged files for public distribution. Avoid *r2-object-storage*, *R2 backup*, *Gallery R2* or *storage site*. |
| Public distribution mirror | A temporary Vercel Blob copy of selected public Object Library files. A [verified publication receipt](transport/README.md#public-distribution-mirror) supplies direct browser URLs. |
| Gallery Site R2 | The serving R2 bucket bound to the live Anatomy Gallery Worker (`med-assets-model-survey.landy123007.chatgpt.site`) holding immutable content-addressed release packs and indexed public assets. Avoid *Object Library*, *R2 backup*, *backup bucket* or *storage site*. |
| Local recovery cache | Ignored repository-local storage (such as `.local/recovery/` and `.artifacts/recovery-cache/`) holding verified copies for offline builds, delivery-only artifacts or restricted local-only media. |
| Collection archive | A pinned ZIP archive in Object Library preserving cold source inputs or playback inputs outside normal Git LFS checkouts, indexed in `transport/collection-archives.json`. |
| Release pack | An immutable raw-concatenated byte bundle stored in Gallery Site R2 under `assets/sha256/<pack-sha256>`. A single-member pack has offset zero and keeps the original file’s SHA-256. |
| Release manifest | The pinned map for a Gallery release binding every public URL to its member digest, release pack digest, byte offset, byte length and HTTP metadata. |
| Release backup archive | A multipart archive in Object Library under `library/med-assets/gallery/` containing a Gallery release’s exact manifest, all release packs and offline HTML for independent recovery. |
| Delivery index | The public write-admitted asset catalog (`delivery-index.json`) declaring `/assets/<sha256>/<name>` routes served from Gallery Site R2 as single-member packs. |
| Delivery-only artifact | A retained public Gallery file with no remaining tracked source path in Git, recovered by exact digest from Gallery Site R2 or `.local/recovery/delivery/<sha256>`. |
| Local-only media | Restricted or non-public media (such as Image 2.6 films) kept in private recovery storage and excluded from Gallery Site R2, Object Library and portable exports. |
| Portable player export | A static directory extracted from older packed releases for standalone sweep and Worked exam playback. The [historical exporter](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) runs in its original checkout. |

## Anatomy and spatial alignment

**Source subject**

The person, specimen, atlas reference or synthetic anatomy represented by an input.

**Specimen**

A physical anatomical sample represented by an input.

**Anatomical surface**

A represented boundary of an anatomical structure.

**Anatomical frame**

A coordinate system with a defined origin, axes, anatomical directions,
laterality, and units.

**Native frame**

The anatomical frame retained from a specific source.

**Shared frame**

A frame in which multiple assets have documented relative positions,
orientations, and scale. The evidence may come from the original source
or from registration to a common reference.

**Registration**

Alignment of assets to a shared frame using corresponding anatomy. A
registration specifies the transformations that establish their relative
placement.

**Pose**

A reversible articulated or physiological configuration applied to a **base asset**
or **named part** without storing a separate geometry, such as knee flexion,
arm abduction, or supine flattening.

## Ultrasound acquisition

[Guides and Scanner](sites/workbench/README.md) use the selected regional study. The [frozen tours](docs/ultrasound/frozen-tours.md) describe the earlier player. A **Worked visit** is a [preserved case declaration](lessons/ultrasound-anatomy/README.md#worked-visits) with chapters and saved acquisitions. **Development** in those records refers to the archived Workbench interface.

| Term | Meaning |
| --- | --- |
| Ultrasound Anatomy | The independently versioned teaching product. [Delivery strategy](docs/ultrasound/README.md#delivery-strategy) |
| Ultrasound Guides | The learner-facing application, shortened to **Guides** in context. Gallery and Pages share a teaching selection. Their [player builds](docs/ultrasound/README.md#delivery-strategy) can differ. |
| Workbench Scanner | The local inspection and development interface, shortened to **Scanner**. |
| Promotion | Approve the teaching selection by merging its [review PR](docs/adr/0008-promote-ultrasound-guides-by-pr.md). [Pages](sites/workbench/delivery/README.md#github-pages-from-main) publishes verified builds from `main`. Gallery publication requires a separate decision. |
| Adverse control | A deliberate change used to test whether verification catches a problem. For example, replace an image while keeping its old receipt and check that verification rejects it. For a protected comparison, change the simulation and check that the protected pixels stay identical. |
| Scan region | A scannable anatomical area or pregnancy stage in the player. A **regional volume** supplies its coordinate frame, contact surfaces, acoustic field and display meshes. Several guides can share the same volume. |
| Patient orientation | A regional volume stores orthogonal unit vectors for headward (**up**) and anterior (**front**) in its native coordinates. Both viewers use these directions to orient the body. |
| Guided action | A learning task with an objective and one or more steps. A step can use a sweep, a saved probe position or an anatomy comparison. The player calls a guided action a **guide**. |
| Guide step | A named stop with a cue and a target, such as a protocol view. The same step supports demonstration (**Watch**), a probe orientation exercise with a simulated target (**Match angle**) and free scanning (**Explore**). Moving independently retains the selected stop for return. |
| Protocol View | A reusable acquisition target with its required landmarks. Different cases and probe poses can illustrate the same target. A saved preset records one specific acquisition. |
| Probe pose | Position and orientation of the transducer relative to the patient, including its contact point and indicator direction. Orbiting the viewing camera preserves the probe pose. |
| Probe grip | The point on the probe housing grabbed for a slide. **Grip slip** is its on-screen separation from the cursor. |
| Contact point | The skin location that anchors the probe pose. A slide moves this point along the skin. |
| Aperture support | The fraction of the probe's imaging line in contact with the skin. Full support along this line can coexist with gaps elsewhere on the probe face. |
| Slide orientation | **Follow skin** turns the probe with the local surface. **Fixed in space** preserves its orientation relative to the patient. |
| Scan plane | The two-dimensional slice through the anatomy defined by the beam direction and the lateral axis of the probe. |
| Imaging field | The part of the scan plane sampled by the probe. In the thyroid tour a linear array samples parallel lines across a rectangle of specified width and depth. |
| Imaging sector | A fan-shaped imaging field produced by a curved or phased array. Its opening angle and depth determine how much of the slice appears in the image. |
| Anatomical section | The anatomy intersected by the scan plane. Labels identify structures in that slice. |
| B-mode rendering | Formation of a grayscale ultrasound image from modeled tissues in the imaging field. Brightness represents modeled echo strength. |
| Simulated B-mode frame | One grayscale image rendered for a specific case, probe pose and instant. |
| Labeled tissue overlay | A map of the tissues in the anatomical section, aligned to the corresponding pixels of the simulated B-mode frame. |
| Scenario | A teaching context such as AAA screening. A **case** is one modeled visit within that context, with its own anatomy, referral, findings and limits. |
| Tour | A teaching sequence with one timeline. Each named section uses a frame range from a sweep with the case parameters for that visit. Several sections can use the same sweep. An **exam tour** follows one case from referral through acquisitions to an impression. |
| Sweep | An ordered movement through probe poses. A **keyframe** identifies a named view in the sweep. A phase describes a portion of the movement, such as finding the acoustic window or rotating the probe. |
| Interpolated sweep | A local series of simulated probe poses around one saved acquisition. A **slide** moves the contact along the skin. A **fan** pivots at a fixed contact. The saved plane anchors the sweep. A guide may link separate sweeps without implying continuous motion between them. |
| Primary acquisition | The case-specific pose, scan, tissue overlay and measurements used to teach the chapter itself. |
| Anatomy companion | A secondary anatomy view for a chapter, such as a separate subject or a comparison variant. |
| Reference keyframe | A named pose in a sweep with a corresponding acquired ultrasound for comparison. A reference from another case illustrates the view and retains its own scale and anatomy. |

## Gallery presentation

**System assembly**

The gallery overview showing structures together with the placement and scale
documented for that grouping. A system can have more than one assembly plate
when its regions or variants have separate frames.

**Asset detail**

A focused gallery presentation of a structure, junction, route, or pose.
A detail can use an independent viewing scale or depict a schematic.

**View**

The camera direction and projection used to present an asset or assembly.

## Assembly status

**Partial assembly**

A system assembly with documented placement for selected structures or
regions of the intended system route.

**Illustrative placement**

An arrangement that uses staged positions or display scale to make a
teaching relationship visible.
