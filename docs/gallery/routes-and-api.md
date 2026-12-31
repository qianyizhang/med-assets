# Gallery routes and API

A page link restores a visitor’s place, an asset URL identifies exact bytes and an API response supplies data. Preserve these contracts independently. The [publication record](../../sites/anatomy-gallery/snapshot-reference.json) identifies the deployed build. A [local build](../../sites/anatomy-gallery/README.md#restore-and-build-locally) uses its own selections and the same pack resolver as the Worker.

## Page links

Use the [router](../../sites/anatomy-gallery/app/src/content/gallery/Gallery.jsx) for supported fragments and the [deployed study catalog](https://med-assets-model-survey.landy123007.chatgpt.site/api/gallery/v1/studies) for the selected lesson IDs, ordered stops and reviews. [Catalog source](../../sites/anatomy-gallery/app/src/content/gallery/catalog.js) · [Compatibility tests](../../sites/anatomy-gallery/app/tests/gallery-contract.test.mjs) · [Earlier address inventory](https://github.com/qianyizhang/med-assets/blob/5ebb90fdba692284f3dfde589eacae10d84030eb/docs/gallery/routes-and-api.md#page-links)

Open fragments on the Site root. The hosting shell can add `?view=1` before the fragment. Put Gallery state after the fragment. Preserve issued links on reload, Back and return navigation.

| Link | Compatibility promise |
| --- | --- |
| `/#/library?q=<query>` | Browse [maintained families and ultrasound models](asset-library.md#what-the-visitor-sees). An exact export path or full SHA-256 can also find a historical file. URL-encode the query. |
| `/#/library/<family>/<revision>` | A family opens its recommendation. An exact revision keeps its own identity and assessment. Preserve [filter and sort state](../../sites/anatomy-gallery/app/src/content/gallery/Library.jsx) on return. |
| `?file=<sha256>` on a revision | Select an exact export. When files share a digest, [the link builder](../../sites/anatomy-gallery/app/src/content/gallery/library-view.js) adds `&export=<encoded path>` for a nondefault file. Reject a mismatched selection. |
| `/#/use-cases` and `/#/use-cases/lessons` | The first lists maintained collections. Earlier lessons remain available at the second address and through their individual bookmarks. |
| `/#/use-cases/<lesson>/<stop>` | Use the catalog’s stop ID when provided. Preserve language and the originating detail when supported. [Body Systems](use-cases/body-systems.md) uses `detail` and `view=development` to reopen a teaching check. |
| `/#/compare/<review>` | Open the [authored evidence](../../sites/anatomy-gallery/app/src/content/gallery/static-reviews.json) or dedicated comparison. A blind adrenal link preserves finish and side order. |
| `/#/stage/<version>?view=<encoded JSON>` | Reopen the versioned preset. Preserve a supported encoded `from` destination. Bare Stage accepts a local GLB. |
| `/#/archive` | The retired archive and its dental bookmarks open **View unavailable**. |
| `/guides/?from=gallery` | Include the [selected Guides package](../../sites/anatomy-gallery/README.md#include-ultrasound-guides) to enable the learner entry. Redirect `/guides` with 308 and preserve query and fragment. Old ultrasound, sweep and teaching-board bookmarks explain retirement when Guides is present. |

### Legacy page handoffs

Keep `#swirendo_fdi31`, `#family-<id>` and the [adrenal review bookmarks](../../sites/anatomy-gallery/app/src/content/gallery/catalog.js) bound to their original destinations. Preserve the [Library aliases](../../sites/anatomy-gallery/app/src/content/gallery/library-view.js), exact revision history and unavailable-file notices. For retired `compare/bronchial-r13` links use the exact r13 Library revision. The Survey planning report and kidney trial open **View unavailable**. Use the [frozen v10 rehearsal](../../sites/anatomy-gallery/README.md#replay-frozen-v10) for the old catalog.

The [collection ledger](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) records the historical handoffs. Gallery now owns the public entry points. The six former Site addresses remain in the dated records. Before replacing a consumed page address, test its path and fragments through the destination, reload, Back and return links. Match handoff rules to the named HTML paths. Retire internal beta aliases when their readers move under the [retention policy](../WORKFLOW.md#retention).

Keep page and file mappings independently restorable. After a failed handoff, restore the previous page mapping and recheck its bookmarks and pinned file responses. A Gallery rollback also restores its snapshot and presentation bindings. The [publication record](../../sites/anatomy-gallery/snapshot-reference.json) identifies the current Gallery rollback. The [November 22 release record](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#public-release-and-readback) retains the earlier rollback points. Replacing a retained specialist viewer requires checking its selected interactions and saved state. Full host shutdown has its own [consumer and recovery decision](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/AG-GAL-008-retire-head-and-neck-host.md).

## Data and file endpoints

| Request | Response and failure behavior |
| --- | --- |
| `GET /changelog.md` | Exact UTF-8 Markdown from the [Gallery changelog](../../sites/anatomy-gallery/changelog.md) pinned in this release. HEAD returns the same headers with no body. Other methods return 405. |
| `GET /api/gallery/v1/studies` | Read-only schema, authored lessons and reviews with export hashes. An empty stop list identifies a lesson opened at its base route. HEAD returns no body. Other methods return 405. |
| `GET /assets/index.json` | Site delivery declarations with filenames, sizes, media types and SHA-256 values. This is a file index. The Library's lineage, editorial review and lesson records provide different information. A declared route can precede upload. |
| `GET /assets/<sha256>/<name>` | Exact file bytes. HEAD, byte ranges, ETag and conditional reads follow the [asset handler](../../sites/anatomy-gallery/app/src/content/shared/r2-assets.js). An unknown route returns 404. A declared object with absent or mismatched storage metadata returns 503. The shared scene also checks byte length and SHA-256 before decoding. |
| `PUT /assets/<sha256>/<name>` | Existing guarded upload flow. Requires owner or time-limited upload authorization and checks the declared size and digest. [Storage policy](../../transport/README.md) |

The [release handler](../../sites/anatomy-gallery/app/src/content/shared/release-delivery.js) owns public reads. The protected framework owns snapshot, presentation and deployment endpoints. The public index determines upload eligibility. In a [packed preview](../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player), ranges are relative to each member. Restore the verified pack after a missing or corrupt member. For [refinement comparisons](README.md#teaching-refinements), [recover sources](../../reviews/teaching-assessments/refinement-economy/README.md#serve-recovered-candidates-locally) before building.

## Sharing and authorship

**Share this view** encodes state in the URL without a server write. The [preset codec](../../sites/anatomy-gallery/app/src/content/gallery/presets.js) owns accepted versions, model identity, part, appearance, camera and return paths. Preserve all v1 defaults, including projection and output dimensions. Extend the schema when reproducing a view needs additional state, such as cardiac phase or a selected section. Invalid or unavailable inputs need explicit recovery states.

The [WebP exporter](../../sites/anatomy-gallery/app/src/content/gallery/poster.js) embeds the preset URL and renderer identity in XMP. Local exports record the filename instead of a shareable URL. A shared link never changes an authored review or lesson selection.

Add a study to the read API only when a lesson or review owns it. General asset discovery is outside this API. Verify new links with the [authoring checks](README.md#author-a-gallery-entry), including invalid presets, local GLBs, the rubric and legacy bookmarks.
