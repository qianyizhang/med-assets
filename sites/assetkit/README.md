# Local AssetKit

From the repository root run `uv run assetkit serve`. Open [the local library](http://127.0.0.1:8891/) or choose another port with `--port`. Stop it with Ctrl+C. It binds IPv4 loopback and serves reviewed local files by digest. No remote payloads are fetched.

Use the [repository setup](../../README.md#local-checkout) and hydrate the desired models. Interactive 3D reuses the pinned module files in `.local/viewer-inputs/vendor/`. Restore them through [Gallery recovery](../anatomy-gallery/README.md#restore-and-build-locally) using the [viewer lock](../anatomy-gallery/viewer.lock.json). A running Gallery or ultrasound player is unnecessary.

## Find the right records

Use the [AssetKit glossary](../../src/assetkit/GLOSSARY.md) to distinguish revision status, teaching selection and Gallery recommendation.

The [Overview](http://127.0.0.1:8891/) separates maintained 3D assets, revisions, export keys and distinct verified local paths. A default revision opens first. Additional maintained revisions count too. Each total opens its own records. Product coverage includes **all revision statuses**. A model can serve several products, and an export can supply several roles in one product.

| Question | Start here |
| --- | --- |
| What do we support? | [Assets](http://127.0.0.1:8891/#assets) starts with maintained revisions. Switch among previews, revisions, exact exports and assessments. Expand a revision to see its matching exports. |
| Where is a draft being used? | [Products](http://127.0.0.1:8891/#products/guides) lists the selected regional study, its upstream and acquisition references, and other product contexts. [Drafts in Guides](http://127.0.0.1:8891/#maintenance/drafts) distinguishes direct regional, contact and display inputs from supporting references. |
| Which revision does Gallery recommend? | [Gallery Library](http://127.0.0.1:8891/#products/gallery) reads recommendation, listing and family media roles from the exact admission route. A retained export may serve a recommended route. |
| Which task was assessed? | The [teaching register](http://127.0.0.1:8891/#assets?view=assessments&state=all&review=selected) shows selected tasks. [Ultrasound workbench evidence](http://127.0.0.1:8891/#assets?view=assessments&state=all&review=ultrasound) has separate chapters, scope, scores and witnesses. Choose **Evidence** to open the corresponding assessment. |
| What must change together? | [Shared sources](http://127.0.0.1:8891/#relationships) groups registered pairs by source. Open **Dependencies** to trace exact upstream exports, derived revisions and consumers. Open **Similar assets** for discovery and review. |
| What needs attention? | [Review queue](http://127.0.0.1:8891/#maintenance) lists current findings, including reopened source decisions. Accepted exemptions, provisional inputs, on-promotion checks and earlier consolidations have their own lists. Geometry checks and recovery tests run separately. |

Anatomy, product and dependency filters combine on one export. Use **Filters → Asset status** to constrain the whole lineage independently of **Revision status**. For example, select maintained assets and draft revisions to find experiments in supported packages. A matching playback archive identifies preserved bytes. A missing product link can also identify a recipe input. Check the [lifecycle evidence](../../reviews/ultrasound/README.md#review-lifecycle-and-replay) and [retention procedure](../../docs/WORKFLOW.md#retention) before changing any status.

Choose **All statuses** in the asset grid to include lessons, diagrams and path searches for undeclared files. Lessons and diagrams have their own owners and carry no 3D lifecycle. A file card describes its role and availability and lets you copy the path. The viewer serves only verified media. Search gives no additional filesystem access. Copy the URL to share a filtered view with someone running the same checkout.

[Bio OS](http://127.0.0.1:8891/#products/bio-os) separates display geometry from source inputs needed for regeneration. [The handoff ledger](../../lessons/bio-os/README.md) identifies the reviewed uses. JSON and generator files have saved inspection pairs, with color on the left and a neutral view on the right. The viewer never executes a generator. Open Film Studio for a moving view.

## Inspect an asset

**Copy ID** beside an export copies its full key, including the revision. Paste it into the Overview search to open the exact export or into Assets to filter the grid. For example, `uv run assetkit show anatomy:kuczynski:trabecular-reference@comparison-2026-10-23:reference` opens the exact comparison mesh. In Compare each selector has its own copy button.

- **Inspect** opens the matching export with its status, role, readers, assessment evidence and source. Rotate by dragging or using the arrow keys. Zoom with the wheel or plus and minus. Home restores the camera. Inspect a single mesh, change opacity, show wireframe or play an available animation.
- **Compare** shows two independently framed exports. Cameras link by default only for matching declared frames and source subjects. Linked views do not establish physical scale, registration or motion equivalence.
- **Relationships** opens the dependency view for this export. Expand a reader to see other exports it uses. Check dynamic and external readers separately.
- **Refresh** rebuilds the current view from disk and reuses unchanged file digests. Browser Cache Storage holds disposable thumbnails by bytes and rendering settings. Clear this origin’s site data to remove them. Each model request verifies its payload again.

GLB and packed meshes render locally. Packed meshes use neutral material. Voxel grids use the declared affine when available. Blender files use saved evidence or a labeled related preview where available. Raw volume data has no surface viewer. An indexed route does not prove remote availability. The [CLI](../../src/assetkit/README.md) exposes the same inventory and maintenance findings.

**Inspection views** in the side panel open a named angle on an exact export. For example, the esophageal wall starts at the wedge and the parathyroid locator starts from behind. **Isolate part** acts on all the drawing primitives in an object. It can also show a named group such as the lymph node interior. [Inspection settings](inspection.js) bind the export key and digest. Check both the thumbnail and full model before adding a view. Similarity keeps a common camera and scale.

**Recovery cache** means the declared original is absent from the checkout and AssetKit verified a local copy against its exact size and SHA-256. For an absent control, use the [Gallery or collection recovery command](../../src/assetkit/README.md#historical-source-recovery) and refresh. A conflicting checkout file takes precedence and blocks substitution. Review images use the exact local original or verified cached original when available. A registered WebP fallback is labeled **Verified display copy**.

## Similar assets

[Similar assets](http://127.0.0.1:8891/#similar) opens the **Maintained** shortlist. Use **Reset filters** to return there. Search names, export IDs or decision reasons. Counts reflect the search and the other active filters.

| Filter | What it selects |
| --- | --- |
| Scope | **Maintained** requires two maintained revisions. **Historical** includes a retained or retired revision, even when the other is maintained. **Draft** covers the remaining development pairs. **All** includes the entire shortlist. |
| Review status | **Unreviewed** has no decision. **Reopened** means recorded evidence changed. **Needs decision** means a reviewer chose Investigate. **Reviewed** includes settled decisions. |
| Relationship | Choose a file, geometry or source relationship. The first geometry selection measures the shortlist. Use **Retry check** if it fails. A verified duplicate file or shared-source decision gets its own filter. The detail panel still reports the geometry separately. |

**Maintenance plan only** narrows results to [registered maintenance pairs](http://127.0.0.1:8891/#similar/maintenance). **Discovery filters** exposes weaker leads and individual screening signals. Weak leads are excluded from the default review counts. Geometry checks cover shortlisted pairs. Choose **All** and **Include weaker leads** to browse every candidate.

Choose **Shared source only** for dependencies established by source evidence without a measured surface match. The [muscle comparisons](../../models/muscle/README.md#shared-regional-parts) open on the relevant parts. **Source parts** frames the seven named eye parts in the default right scene. The replay also checks the left scene. **Shared only** requires a measured match. **Side by side** restores the full default scenes.

Open a pair for its measured relationship, component differences, source, recipe and review. Expand **Component differences** and choose **Inspect part** to frame two components. **Record decision** resolves an investigation. **Edit decision** revisits a settled pair. Visibility presets require exact containment. The [Tissue heartbeat](../../heart/Cardiac_Atlas_Animated/README.md#reproduce) uses an offline material recipe.

**Find similar assets** in the inspector searches all candidates for the selected export. **Review pair** in Compare opens any two supported model exports. Direct links can open drafts or historical comparisons. The [decision guide](../../reviews/asset-similarity/README.md) describes the evidence and maintenance limits.

Asset files are read-only. Only an explicit **Save decision** updates the local version-controlled review file. Browser drafts last until reload. The first similarity request screens local geometry. Without NumPy, search uses only metadata and file identities. Refresh clears in-memory results and rechecks the library.

## Browser check

With the server running and Playwright and Chrome configured as for Workbench, run `node sites/assetkit/browser.mjs http://127.0.0.1:8891 .artifacts/assetkit-browser`. The harness uses `MODEL_SURVEY_PLAYWRIGHT_MODULE` and `MODEL_SURVEY_BROWSER` when supplied. It checks the totals against real export keys and exercises navigation, assessment deep links, product roles, draft decisions, keyboard inspection, comparison, local recovery, packed meshes, diagrams and playback. The refresh test simulates a failed request and a changed check in the browser only.

For similarity checks run `node sites/assetkit/similar.browser.mjs http://127.0.0.1:8891 .artifacts/assetkit-similarity --survey` with the same Chrome configuration. The harness leaves the review ledger unchanged.
