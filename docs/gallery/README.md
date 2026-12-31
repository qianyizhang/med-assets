# Gallery product requirements

Enter [Anatomy Gallery](../../sites/anatomy-gallery/README.md) through **Asset Library** or **Use Cases**. Open **Compare** and **3D Stage** from Tools or the relevant record. The [route guide](routes-and-api.md#page-links) describes implemented journeys. The surface requirements below also cover planned capabilities.

| Surface PRD | Visitor’s question | Record it owns |
| --- | --- | --- |
| [Asset Library](asset-library.md) | Which asset and revision can I reuse? | Curated index and asset pages |
| [Use Cases](use-cases/README.md) | What does this teach, and what needs work? | Collections, teaching sequences and their Development views |
| [Compare](#compare) · Tool | What changed, and does it matter? | Comparison session and saved review |
| [3D Stage](#3d-stage) · Tool | How do I compose, share or export this view? | Versioned preset and its exported image |

The [design guide](design.md) owns navigation and presentation. Packages own exports and credits. Reviews own evidence and decisions.

Use the [glossary](../../GLOSSARY.md#gallery-and-surfaces) for canonical names. The [collection ledger](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) records implemented destinations and retained external viewers. The [route guide](routes-and-api.md#legacy-page-handoffs) owns page compatibility and the [campaign](../../records/campaigns/anatomy-gallery-consolidation.md) records completion and follow-up work.

## Site and media governance

Give each Gallery experience an address on the existing Site. Preserve consumed bookmarks and evidence links. Model Survey names the dated catalogue. [Ultrasound Guides](../ultrasound/README.md#delivery-strategy) has its own player and release cycle on Gallery and Pages. Scanner stays local. Replaying the frozen Development views requires the [archived launcher](../../sites/workbench/README.md#historical-playback) and matching private inputs.

Follow the [Library discovery rules](asset-library.md) for maintained families and exact historical lookups. Use the shared [Stage](#3d-stage) for interactive model showcases. Keep narrative and evidence in the lesson or review and pass the scene preset to Stage.

Follow the [display image policy](design.md#display-images) and the [storage and delivery policy](../../transport/README.md) when adding or migrating a surface.

## Compare

[Compare](../../sites/anatomy-gallery/app/src/content/gallery/Compare.jsx) opens authored reviews, including the [blind adrenal pair](https://med-assets-model-survey.landy123007.chatgpt.site/#/compare/adrenal-r04-r05). Keep exploratory views disposable. Save a finding with the question, exact inputs and presets, matched witnesses, reviewer, date, limits and attribution. Link the appropriate rubric and task scores. A single revision can be compared with source evidence. Keep captions and source links available if optional images fail.

General pair selection remains planned. Match framing, light and material where relevant. Label independent frames and scales. Require alignment and physical scale for overlays or displacement measurements. Adopting a new revision remains the lesson author’s decision.

### Teaching refinements

The [offline deck](../../sites/anatomy-gallery/README.md#offline-teaching-deck) replaces retired comparison boards. Use [target reviews](../../records/campaigns/teaching-asset-target.md), [reopened exemptions](../../records/campaigns/teaching-exemption-recheck.md) and [refinements](../../records/campaigns/teaching-asset-refinement.md) for decisions about the exact export and task.

## 3D Stage

Preserve the originating portrait, lesson or review when opening a [shared scene](../../sites/anatomy-gallery/app/src/content/gallery/Scene.jsx). Pin the export and reproducible state, including phase or frame for motion. Use a new preset version when the rendering recipe changes. Keep older links readable. Try local GLBs in Stage, but require a retrievable revision for a public preset.

Reopen a [shared view](routes-and-api.md#sharing-and-authorship) in a fresh session. Check the part, angle, finish, framing and return path. If bytes are missing, identify the affected revision and offer the retained poster where available. Keep original review images and their provenance independently of share links.

## Release versioning

Use [Semantic Versioning](https://semver.org/spec/v2.0.0.html) for Gallery product releases. The [changelog](../../sites/anatomy-gallery/changelog.md) names the product milestones. The [publication record](../../sites/anatomy-gallery/snapshot-reference.json) binds each recorded deployment to its Site build number, saved version ID, byte pins and rollback. Staging, deployment retries and edits to the release history can carry the same product version across Site builds. Independently released meshes retain their own [asset versions](../WORKFLOW.md#asset-releases).

Use the [build 24 recovery procedure](../../sites/anatomy-gallery/README.md#reproduce-gallery-052-build-24) for the published 0.5.2 source and evidence selection. The edition date comes from the first release heading in the changelog. End that heading with ` · YYYY-MM-DD`. Keep original survey dates and dated teaching checks with their records.

Batch compatible fixes into patches and use minor releases for compatible capabilities. After `1.0.0`, use a major bump for incompatible changes to the documented public routes, shared-view links or API contracts. The [route and API guide](routes-and-api.md) defines the compatibility surface. Choose the increment by the change visitors and API consumers experience.

Target Gallery `1.0.0` when the [open ultrasound issues](../ultrasound/README.md#known-issues-and-the-v11-target) affecting published tasks are resolved and those tasks pass review. Verify routes, shared links and APIs. Record teaching scope and limits. The separate Ultrasound Anatomy v1.0 milestone confers no clinical qualification.

## Author a Gallery entry

Start with a visitor question and an exact revision. Follow [assessment promotion](../guides/teaching-assessments.md) and [release selection](asset-library.md#making-a-release-selection). Keep route IDs stable and check public download admission separately. The [s1233 adrenal study](../../sites/anatomy-gallery/app/src/content/gallery/adrenal-study.js) works across all four surfaces.

| Surface | Minimal scaffold | Add it to the ordinary Gallery |
| --- | --- | --- |
| Asset Library | Copy the shape of the seated nail record in [reviewed entries](../../sites/anatomy-gallery/app/src/content/gallery/reviewed-entries.json) for a single reviewed export. Supply a stable ID, name, category, use, limits, exact export, portrait and review. Record only assessed axes. | The release compiler includes these reviewed entries in the selected Library. The browser opens `#/library/<id>`. For a revision series, use the s1233 Library record above. Keep each rating on the revision the review assessed. |
| Use Cases | Use the s1233 lesson stops for a model-backed lesson. Each stop has an ID, label, instruction and initial selection. Use the [retained still lessons](../../sites/anatomy-gallery/app/src/content/gallery/SpecialistStills.jsx) for an image-led stop with a source link. | Link the lesson from its owning collection, reserving [Use Cases](../../sites/anatomy-gallery/app/src/content/gallery/UseCases.jsx) for maintained collections, and register its route in [Gallery](../../sites/anatomy-gallery/app/src/content/gallery/Gallery.jsx). Expose stable stop IDs through the [study catalogue](../../sites/anatomy-gallery/app/src/content/gallery/catalog.js). Link the exact Library record and the saved review. |
| Compare | Use the [static review records](../../sites/anatomy-gallery/app/src/content/gallery/static-reviews.json) for an evidence page. Bind the review record, revision, section, witness and finding. Use the s1233 pair for a matched revision comparison with shared ordering and finish. | Static review records already feed the Compare index, page and study API. Use the shared [Evidence](../../sites/anatomy-gallery/app/src/content/gallery/Evidence.jsx) view so an unavailable optional image leaves its caption and the source link reachable. |
| 3D Stage | From an exact model-backed record or lesson stop, open **Inspect in 3D**, then **Open in 3D Stage**. Frame the question, choose the part and appearance, and save **Share this view** and **Export WebP**. The URL is the preset. It stores the exact export and camera, with an optional return path. | Use [the existing Scene](../../sites/anatomy-gallery/app/src/content/gallery/Scene.jsx) or link the saved preset. The [preset codec](../../sites/anatomy-gallery/app/src/content/gallery/presets.js) binds the allowed version, model and return destinations. Use a new version for a new scene recipe. The s1233 scene record is the minimal example. |

Build and serve the [ordinary Site locally](../../sites/anatomy-gallery/README.md#restore-and-build-locally). Run the [focused browser journey](../../sites/anatomy-gallery/README.md#recipes-and-checks) to search the Library, download the exact r05, follow its lesson into Compare, and find the review while an optional section image is unavailable. Open the same r05 in Stage, share the view, reopen it in a fresh session and check the part, appearance and camera. The WebP embeds the shared URL and the view returns to the originating stop.

## Milestones

The published Gallery includes both adrenal journeys. The [release readback](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#public-release-and-readback) exercised the s1233 journey through all four surfaces. The s1233 lesson and revision comparison support shareable versioned views and WebP export. The BodyParts3D family opens its exact source review and keeps a return path to the selected family. The [routes and API](routes-and-api.md) describe the compatibility bookmarks. Existing Blender renders, sections and photographs keep their original evidence bindings.

Schedule general comparison and adoption controls with the first collection that needs them.

**Library coverage.** Follow the [Asset Library coverage rules](asset-library.md#review-coverage) for exact-file selection and rating counts. The [teaching asset review campaign](../../records/campaigns/teaching-asset-review.md) owns collection order and progress.
