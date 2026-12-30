# Local AssetKit

From the repository root run `uv run assetkit serve`. Open [the local library](http://127.0.0.1:8891/) or choose another port with `--port`. Stop it with Ctrl+C. It binds IPv4 loopback and serves reviewed local files by digest. No remote payloads are fetched.

Use the [repository setup](../../README.md#local-checkout) and hydrate the desired models. Interactive 3D reuses the pinned module files in `.local/viewer-inputs/vendor/`. Restore them through [Gallery recovery](../anatomy-gallery/README.md#restore-and-build-locally) using the [viewer lock](../anatomy-gallery/viewer.lock.json). A running Gallery or ultrasound player is unnecessary.

Search matches declared items and undeclared file paths together. File cards show their role and availability and let you copy the path. Selecting a revision state limits results to declared entries. The viewer serves only verified media. A file search result gives no extra access to the filesystem.

## Inspect an asset

**Copy ID** beside an export copies its full key, including the revision. Paste it into Library search or send it to an agent. For example, `uv run assetkit show anatomy:kuczynski:trabecular-reference@comparison-2026-10-23:reference` opens the exact comparison mesh. In Compare each selector has its own copy button.

- **Library** counts one item per 3D asset, lesson or diagram. The heading counts all registered exports belonging to the displayed 3D assets, across revisions. Removing one export changes that total while the asset remains. Filter by collection, format or lifecycle. Select a thumbnail and choose an export. Rotate by dragging or using the arrow keys. Zoom with the wheel or plus and minus. Home restores the camera. Inspect a single mesh, change opacity, show wireframe or play an available animation.
- **Compare** shows two independently framed exports. Cameras link by default only for matching declared frames and source subjects. Linked views do not establish physical scale, registration or motion equivalence.
- **Relationships** follows exact upstream references and derived exports. Expand a consumer to find other exports it uses. Runtime, catalog and recipe uses have distinct meanings. Dynamic and external readers require separate checks.
- **Maintenance** links confirmed storage issues and questions about quality, reuse and lifecycle to their evidence. Before retirement use [the retention procedure](../../docs/WORKFLOW.md#retention).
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

With the server running and Playwright and Chrome configured as for Workbench, run `node sites/assetkit/browser.mjs http://127.0.0.1:8891 .artifacts/assetkit-browser`. The harness uses `MODEL_SURVEY_PLAYWRIGHT_MODULE` and `MODEL_SURVEY_BROWSER` when supplied. It exercises keyboard inspection, comparison, relationships, quality filtering, packed meshes, diagrams, recovery and playback on hydrated inputs.

For similarity checks run `node sites/assetkit/similar.browser.mjs http://127.0.0.1:8891 .artifacts/assetkit-similarity --survey` with the same Chrome configuration. The harness leaves the review ledger unchanged.
