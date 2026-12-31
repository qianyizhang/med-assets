# Anatomy Gallery

[Public Site](https://med-assets-model-survey.landy123007.chatgpt.site/) ·
[Public asset index](https://med-assets-model-survey.landy123007.chatgpt.site/assets/index.json) ·
[Changelog](changelog.md) ([Site endpoint](https://med-assets-model-survey.landy123007.chatgpt.site/changelog.md))

The [publication record](snapshot-reference.json) identifies the live release. Check the deployed Site version against this record before editing.
The [frozen v10 rehearsal](#replay-frozen-v10) opens directly on Asset Library.
Use [AssetKit](../../src/assetkit/README.md#quickstart) for current inventory.

Use the [Gallery authoring guide](../../docs/gallery/README.md#author-a-gallery-entry) to add a Library record, lesson, comparison or Stage view.
See [release versioning](../../docs/gallery/README.md#release-versioning) for product versions, Site builds and the 1.0.0 acceptance scope.

## Gallery entry points

Use the [route and API contract](../../docs/gallery/routes-and-api.md) for bookmarks
and the [collection guide](../../docs/gallery/use-cases/README.md) for visitor flows.
Package owners maintain replay for the [static heart exterior](../../heart/exterior-presentation/r02/README.md),
[first bronchial fork](../../models/bronchial_tree/exports/first-fork-fairing-r15/README.md)
and [imported Blender scenes](../../transport/README.md#editable-blender-sources).

### Ultrasound Anatomy

Gallery serves Ultrasound Anatomy v1.0.1 and retains native meshes, provenance, review scores and on-demand figures in Asset Library. The quiz, progress cards and packed playback remain retired. Open [Ultrasound Guides](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery) from Use Cases. [Include the selected package](#include-ultrasound-guides) to reproduce this entry locally. Without it Gallery keeps the Library view only. The [launch scope](../../docs/ultrasound/README.md#public-release-scope) records the separate product version and the treatment of earlier learner links.

### Offline teaching deck

With hydrated evidence, run `node sites/anatomy-gallery/tools/teaching_deck.mjs` from the root and open `.artifacts/teaching-review/index.html`. The [deck](../../packages/review-deck/README.md) replaces the retired [teaching comparison boards](../../docs/gallery/README.md#teaching-refinements). A retained view repeats the starting image. Notes stay in the browser.

## Owners

| Path | Purpose |
|---|---|
| `app/src/content/`, `app/src/theme.css`, `app/tests/` | Gallery interface, theme, R2 delivery and tests. |
| `app/.openai/hosting.json` | Existing Site identity and DB/BUCKET bindings. |
| `framework.lock.json` | Pinned external framework and frozen ZIP URL/size/hash. |
| `viewer.lock.json` | Official Three.js r180 module and MIT license URLs, sizes and SHA-256 values. |
| [Publication record](snapshot-reference.json) | `livePublication` identifies the deployed Site, app data and Guides. See [historical build 20](https://github.com/qianyizhang/med-assets/blob/34bb68dce5d63eaa49a29d28b12cd469ad1ce1b0/sites/anatomy-gallery/snapshot-reference.json#L45-L88) for the dated delta archive and [transport](../../transport/README.md#gallery-release-recovery) for recovery. |
| `tools/` | Seed recovery, local preview and framework assembly. |
| [Transport tools](../../transport/tools/) | Seed and collection restore, delivery manifest preparation, fetch and upload. |
| `.local/publication/` | Ignored publishing Git checkout; retain its remote ancestry. |
| `.local/gallery-candidate/` | Default location for the candidate preview and browser checks. Bootstrap assembles the generated project from the `app/` overlays. |
| `.local/recovery/` | Original snapshot and framework recovery ZIP. Shared viewer files live in the repository root under `.local/viewer-inputs/`. |

- **Asset bytes** · [Public downloads and R2 migration](../../transport/README.md).
- **Delivery index** · [The source index](app/src/content/assets/delivery-index.json) declares the public asset routes. Assembly writes a byte-identical `r2-trial.json` in the generated project for the protected Worker imported from the pinned framework.

## FDI31 prepared specimen

The [FDI31 specimen](https://med-assets-model-survey.landy123007.chatgpt.site/?view=1#swirendo_fdi31)
checks the Balanced GLB against the published manifest, size and SHA-256.
See the [specimen package](../../reviews/swirendo_fdi31/2026-10-28-balanced-focus/README.md)
and [publication record](snapshot-reference.json) for the archived standalone review.

## Reproduce Gallery 0.5.2 build 24

Use the [release tag](https://github.com/qianyizhang/med-assets/tree/gallery-v0.5.2-build-24) for the exact source and the [build 24 receipt](https://github.com/qianyizhang/med-assets/blob/5104d955ab07ec59065fb0b76ae03be1cbdbb7af/sites/anatomy-gallery/snapshot-reference.json) for the original Site version, Worker and manifest. The tag predates the receipt. The Site publication commit is a separate source history.

In a fresh checkout of `gallery-v0.5.2-build-24`, prepare the [local build inputs](#restore-and-build-locally) and [selected Guides](#include-ultrasound-guides). Use Node 24 and the locked environment. Set `GUIDES` to that standalone directory and `OUT` to an unused absolute path. With the dependencies and viewer already cached, run from the tagged repository root.

```sh
env -u CODEX_SESSION_ID -u CODEX_THREAD_ID uv run --offline python sites/anatomy-gallery/tools/bootstrap.py \
  --offline --clean-build --guides "$GUIDES" \
  --guides-sha256 f3f91ac39e3e908fe03b591400fb3a0869b19a8cdbf4445e1ed5abc68690ded4 --output "$OUT"
node transport/tools/gallery_release.mjs verify "$OUT/release" \
  --manifest-sha256 6387c4b7f93d48178c3a922efe17d37e10ad4e2820bee433c181e1be3b24d960
```

The manifest binds the offline HTML and 1,286 deployment packs. The Site stores its own HTML and snapshot under separate pins. Preserve the original archive and publishing ancestry for [release recovery](../../transport/README.md#gallery-release-recovery).

Build 24 still carries a retired relative image link in the [epididymis review](../../reviews/testes/2026-10-30-native-epididymis/README.md). The integration on `main` keeps the historical image link correction. It changes one review route, its pack and the generated HTML. The Guides package and the other 1,725 routes match. Use a fresh manifest for any future release. Merging the integration does not publish Gallery.

## Restore and build locally

Run the [bootstrap](tools/bootstrap.py) from the repository root with Python 3.12, uv, Git, Node 24 and npm. Hydrate the tracked media, [restore the editable Blender sources](../../transport/README.md#editable-blender-sources), [restore the archived models](../../transport/README.md#on-demand-gallery-revisions) and [restore the exact original image cache](#restore-original-review-pngs) when needed. Supply the frozen ZIP from the [framework lock](framework.lock.json) if the pinned framework checkout or Survey seed is missing.

```sh
uv run python sites/anatomy-gallery/tools/bootstrap.py \
  --backup "$SURVEY_BACKUP_ZIP" --output sites/anatomy-gallery/.local/gallery-candidate
node sites/anatomy-gallery/tools/preview_gallery.mjs sites/anatomy-gallery/.local/gallery-candidate 8858
```

Use `--offline` for subsequent fresh outputs with the pinned viewer files, npm packages and uv wheels already available. Bootstrap verifies the local framework commit, tree, runtime manifest, Site bindings and seed identity on each run. The first run can fetch the pinned Three.js files and MIT license, install the lockfile's npm packages, and fetch the exact Pillow versions. A build appears at `--output` after protected runtime verification and client compilation. For byte-for-byte rehearsal comparisons, prefix the bootstrap command with `env -u CODEX_SESSION_ID -u CODEX_THREAD_ID`. The pinned framework embeds a local chat link in the HTML when either variable contains a valid thread ID.

- **Framework and seed** · Bootstrap can use the existing `.local/publication` checkout and `app/src/data.json`, or recover missing inputs from the verified ZIP into `.local/bootstrap`. Supply another pinned checkout with `--source` and an exact seed or immutable snapshot with `--seed`. The restored Model Survey seed keeps its recorded bytes. The assembled app uses the Anatomy Gallery title. The first release heading in [the changelog](changelog.md) must end in an ISO calendar date after the final ` · ` separator. That date identifies the Gallery edition in the header. The original survey cutoff stays in `survey.asOf` and query timestamps stay unchanged.
- **Viewer inputs** · Bootstrap verifies the sizes and hashes in [the viewer lock](viewer.lock.json) from the repository’s `.local/viewer-inputs/` by default. Use `--viewer-inputs` to point at another copy. To recover from a corrupt cache, restore into a fresh path with [the viewer command](tools/gallery_runtime.py) and use that directory.
- **Review displays** · [Display bindings](../../sources/display-derivatives.json) pin the original PNG and the lossless WebP at inspection resolution. Bootstrap verifies displays marked `outputTracked` against Git LFS. It generates the remaining displays with Pillow 11.3.0 and libwebp 1.5.0 or Pillow 12.2.0 and libwebp 1.6.0. The lossless WebP settings preserve exact decoded RGBA.

The candidate build writes the manifest and pack files below `release/`. The
generated Worker uses route, member and pack tables generated from that manifest under
`src/content/assets/`.
The preview verifies the local packs, then streams member slices using the same
route resolver as the Worker. The public asset index still owns upload
admission. The frozen v10 rehearsal reads its own recorded resources.

See [Library selections](../../docs/gallery/asset-library.md#making-a-release-selection)
and the [route and API contract](../../docs/gallery/routes-and-api.md).

### Include Ultrasound Guides

Build the [standalone candidate](../workbench/delivery/README.md#build-the-release-candidate) first. Keep its printed `releaseSha256` as `GUIDES_SHA256` outside the output. Supply the directory and expected digest together.

```sh
uv run --offline python sites/anatomy-gallery/tools/bootstrap.py --offline \
  --output .artifacts/gallery-with-guides \
  --guides .artifacts/guides-release --guides-sha256 "$GUIDES_SHA256"
```

[Assembly](tools/guides.mjs) verifies the inventory, candidate scope and selected files before enabling the Use Cases link. Each Guides file has one independent Gallery object with its original digest. A precompressed pack remains byte-identical. The Worker serves the canonical `/guides/` entry and its relative assets. The Gallery link adds `?from=gallery` for return navigation. Retired lesson bookmarks explain the change. The former player and data endpoints remain closed.

For recovery, verify the [Gallery release](../../transport/README.md#gallery-release-recovery) against its own manifest digest. The manifest records `recovery.guides.inventorySha256` and the file count. For every `/guides/` route, recover its one-member object under the relative path after that prefix. Include `inventory.json`. Verify the recovered directory with the independent Guides digest before reuse. The two digests identify different artifacts.

### Packed ultrasound checks

The candidate checks every ultrasound Library download and review figure, rejects retired player assets and checks the study API. With Guides selected it also tests entry, return, redirects, legacy explanations and retry after a missing pack. Historical Worked delivery has its own [replay records](../../experiments/ultrasound-sweep/gallery-worked/README.md).

Bootstrap reuses verified packs and npm installs in `.local/build-cache/`. Each build checks its own dependency copy before Vite writes. Bootstrap rebuilds missing or damaged npm seeds from the lockfile. Use `--clean-build` for a fresh install and seal, or `MED_ASSETS_GALLERY_BUILD_CACHE` to share a cache across worktrees. Retire the cache after builders stop. Keep [release recovery](../../transport/README.md#gallery-release-recovery) separate.

Set the browser environment from [Recipes and checks](#recipes-and-checks), then run the maintained ultrasound checks through a pinned loopback preview.

```sh
node sites/anatomy-gallery/tools/verify_packed_ultrasound.mjs "$CANDIDATE" "$MANIFEST_SHA256"
```

The command starts a disposable preview of the built app, checks the independent manifest pin, and stops the preview after the checks. For a custom slice probe, start the same server with `MODEL_SURVEY_MANIFEST_SHA256="$MANIFEST_SHA256" node sites/anatomy-gallery/tools/preview_gallery.mjs "$CANDIDATE" 8858` and use its loopback URL. See the [Library selection check](../../docs/ultrasound/asset-map.md#inventory-replay-and-checks) for the corresponding inventory check.

### Recover a release or export the player

Follow [Gallery release recovery](../../transport/README.md#gallery-release-recovery)
to verify or repair the release. Set `RELEASE` to the verified directory and
`RELEASE_SHA256` to its manifest pin. Run the preview in its own terminal.

```sh
MODEL_SURVEY_MANIFEST_SHA256="$RELEASE_SHA256" node sites/anatomy-gallery/tools/preview_gallery.mjs "$RELEASE" 8858
```

The [historical launcher](../workbench/README.md#historical-playback) resolves frozen sweep, Worked and cardiac links.
Use the [original export command](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player)
from checkout `1a081e6c` only for older releases containing the standalone player.

### Replay frozen v10

Use the archived rehearsal for historical route checks. The current builder only
assembles the candidate. The [publication record](snapshot-reference.json) pins
the original Site source at `ae6c41ffe395e7f4cb9bf21eb7aec52e081d39f9`. The local
rehearsal ZIP (3,091,864 bytes) contains the compiled HTML, Worker source and
catalog with the origin-independent Library selection. It uses the existing
delivery cache and Git LFS for asset bytes. Its HTML differs from the deployed HTML.

From the repository root with the local recovery cache present, run

```sh
archive=sites/anatomy-gallery/.local/recovery/v10-ae6c41ff-rehearsal.zip
printf '%s  %s\n' b119d12031aad366c3791f61cde83ec363e87e524e9c81230b14a2ece58fddc3 "$archive" | shasum -a 256 -c - &&
  restored="$(mktemp -d)" &&
  unzip -q "$archive" -d "$restored" &&
  node sites/anatomy-gallery/tools/preview_gallery.mjs "$restored" 8859
```

For a fresh reconstruction, the [historical builder](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/sites/anatomy-gallery/tools/bootstrap.py)
takes `--selection published --source PATH --output FRESH` in that revision
with the original seed and a Site checkout containing the pinned commit.
For the original two-project comparison, use the [paired verifier at
`feee3108`](https://github.com/qianyizhang/med-assets/blob/feee3108c137302d22b7cad2d86c9b5ae851bbeb/sites/anatomy-gallery/tools/verify_release_builds.mjs)
in that checkout with both preview URLs, the corresponding project paths
and a fresh capture directory. Keep the frozen ZIP and release records for
rollback. Current [release checks](#recipes-and-checks) only need the candidate.

For legacy catalogue thumbnails and portraits, the loopback preview can also read
the exact original snapshot from `.local/recovery/previews/snapshot.<sourceSnapshotSha256>.json`.
The retained original snapshot and the standalone offline HTML have their own
recovery paths. Neither supplies the Site's Three.js modules.

### Archive media

#### Restore original review PNGs

The Gallery keeps the original PNG download addresses for tracked WebP review
plates. Use the [packed build 14 backup](snapshot-reference.json) and the
[Gallery release recovery procedure](../../transport/README.md#gallery-release-recovery)
to recover a release containing those exact originals. From the repository root,
use its pinned manifest SHA-256 to populate the delivery cache:

```sh
node sites/anatomy-gallery/tools/restore_display_masters.mjs "$VERIFIED_RELEASE" "$RELEASE_SHA256"
```

This installs only the declared original PNGs into
`sites/anatomy-gallery/.local/recovery/delivery/`, keyed by SHA-256. The
same copies supply historical image routes in an offline source build.
For a historical render audit, use the PNG identity and original path in the
display binding to materialize a verified copy into that review's scratch tree.

A hydrated checkout supplies the retained kidney contact WebP. The retired
dental films and captions remain in [private recovery](../../transport/README.md#restore-an-archived-collection).
Gallery builds and previews exclude that media.

### FDI31 comparison download

The interface-locked research GLB is an exact Gallery download. To make it
available in a source build, follow the [comparison recovery command](../../reviews/swirendo_fdi31/2026-10-27-interface-locked/README.md#download-and-verification).
Packed assembly requires exact bytes for every public route, including this
delivery-only GLB and retained indexed members. Place verified recovery copies
at `.local/recovery/delivery/<sha256>` if the original sources are absent. The
builder checks every copy against the current declaration. A failed build lists
unresolved digests. Restore the packed release to preview it without rebuilding
those source inputs.

### Archived Dental Review media

The cotton tweezers, mouth mirror and prepared-incisor reviews use tracked WebP
witnesses bound in the [display manifest](../../sources/display-derivatives.json).
The tweezers and mirror Studio GLBs have unavailable Library entries with their
exact historical identities. For an authorized audit, the 10 original PNG and
GLB bodies are in the ignored private recovery ZIP
`.artifacts/recovery-cache/private/retired-dental-originals.zip`.

## Candidate Library admission

The [package declarations](app/src/content/gallery/library-packages.json) record the
Survey revision and date. [Admission](library-admission.json) maps issued aliases to
native asset, revision and export IDs or retained entry IDs. Preserve public names
through package moves. `deliveryOnly` omits the archived Survey source link.

The compiler checks routes, byte pins and accepted assessment digests against
`teaching-inputs/assetkit-exports.json` and delivery indexes. Use AssetKit `impact`
to trace an export to its routes.

After updating a package, selection or Library route, use the current compiler
to plan the admission refresh. Run from the repository root with Node 24, uv
and the hydrated teaching evidence used by candidate assembly.

```sh
proposal=$(mktemp)
uv run --offline python sites/anatomy-gallery/tools/framework.py --plan-library-admission > "$proposal" &&
  diff -u sites/anatomy-gallery/library-admission.json "$proposal"
```

Review the native refs, identities and reader changes, then put the reviewed
JSON in `library-admission.json` and run the normal candidate bootstrap. The plan
derives routes and byte pins from the compiler and package records. For a newly
listed file retained outside native scope, give its delivery alias a unique
`entryId` and a `disposition` with its kind, owning evidence path and reason.
Use that ID in the Library package's media list. Remove the retained identity
when retiring its last route or admitting a governed export for the file. The
planner writes only its proposal to standard output.

## Publish

For a cleanup release, compare the current Site source with the assembled
candidate before changing anything live. Check the public index separately
from the packed evidence routes. Test home search, filter restoration, a
lesson, an exact download and the missing-resource path. Keep the existing
Site identity, audience, stored edits and authorized storage bindings.
After deployment, record observed version and content identities. Fix
regressions in a new verified build. An independent offline archive is a
separate storage decision.

| Goal | Acceptance |
| --- | --- |
| Stage packed payloads | Generate the manifest-pinned [transfer and backup inventories](../../transport/README.md#gallery-release-recovery). Probe for existing objects and reconcile conflicts before authorized writes. |
| Package custom Worker | Authorized Data/Sites publication from the generated project. Use `--source` without `--separate-data`. npm builds the client. Source packaging compiles the Worker. |
| Preserve live identity | Reconcile newer remote source. Retain Site/artifact IDs, public audience, owner environment, stored edits, DB/BUCKET and publishing ancestry. Append checked source and exact packaged output through the Sites helper. |
| Verify publication | Check the deployed revision and affected live flow. Apply [transport upload acceptance](../../transport/README.md#upload-acceptance) to uploaded assets. Update `snapshot-reference.json` with deployed identities. [Temporary upload closeout](../../transport/README.md#add-or-reverify-r2-copies). |

## Recipes and checks

The browser checks use Playwright. Optional host overrides include
`MODEL_SURVEY_PLAYWRIGHT_MODULE`, `MODEL_SURVEY_BROWSER` and
`MODEL_SURVEY_PREVIEW_URL`. The Gallery browser runner prints results and saves
captures and any case receipts in case directories under `.artifacts/gallery-verification/`.
Set `MODEL_SURVEY_CAPTURE_DIR` for a dedicated run. Set `MODEL_SURVEY_APP_DIR` to the preview's generated app
directory when it differs from `.local/gallery-candidate`. The Library verifier checks the built catalog against current admission and
delivery records, exact downloads and retained rubric evidence.

Use the [promotion workflow](../../docs/guides/teaching-assessments.md) and
`uv run assetkit review check` for accepted tasks, register and scorecard.
Preview verifies file and image identities. A `teachingView` selects a learner image.
Each export retains its own scores and tasks even when files share a Library route.

Run the browser suites against the local candidate preview with hydrated media. The default run exercises authoring, collections and the shared ovary lesson. Selecting `collections` includes the ovary lesson. The lesson-plates case checks the same candidate through a second origin, including the exact teaching images and the missing-evidence fallback. The packaged family bookmark replay uses the exact public and a test origin in a disposable browser. Pass the packaged project directory to `verify_survey_bookmarks.mjs`.

```sh
python3.12 -m unittest discover -s tests -p 'test_model_survey_*.py' -v
node sites/anatomy-gallery/.local/gallery-candidate/scripts/verify-protected-runtime.mjs
node --test sites/anatomy-gallery/app/tests/r2-assets.test.mjs
node --test sites/anatomy-gallery/app/tests/fdi31-download.test.mjs
node --test sites/anatomy-gallery/tools/pack_gallery.test.mjs
node --test sites/anatomy-gallery/tools/preview_gallery.test.mjs
node sites/anatomy-gallery/tools/verify_gallery.mjs --case authoring
node sites/anatomy-gallery/tools/verify_gallery.mjs
node sites/anatomy-gallery/tools/verify_gallery.mjs --list
node sites/anatomy-gallery/tools/verify_gallery.mjs --worker-only
node sites/anatomy-gallery/tools/verify_gallery.mjs --case release
node sites/anatomy-gallery/tools/verify_gallery.mjs --suite catalog --suite scenes
node sites/anatomy-gallery/tools/verify_gallery.mjs --suite lessons --suite evidence
node sites/anatomy-gallery/tools/verify_gallery.mjs --case library
node sites/anatomy-gallery/tools/verify_gallery.mjs --all
```

Set `MODEL_SURVEY_APP_DIR` to the fresh candidate and `MODEL_SURVEY_PREVIEW_URL` to its loopback origin. The [release case](tools/verification/release.mjs) compares the compiled catalog with its inputs, tests the generated Worker and checks the same release on two origins. The resulting `release/release-browser.json` records the HTML, study API, downloads and evidence identities. Use `--worker-only` without a preview to check packed reads, ranges, missing objects and write admission against simulated storage.

Use `--case ovary` for bilingual entries and image recovery, `--case refinement-scenes`
for both [shared Cardiac Atlas](../../heart/Cardiac_Atlas_Animated/exports/shared-source-r01/)
lessons and `--case layer-lessons` for landmark marking, camera retention, rejection,
retry and WebGL fallback. Hydrate the [right-arm](../../lessons/right-arm-parts/plates/),
[salivary](../../lessons/salivary-practice/plates/) and [pelvic](app/src/content/gallery/part-images/)
plates before assembly.

## Retention

Keep the frozen ZIP and its delivery entry while the framework or Survey depends
on it. Preserve source and license records, publishing ancestry, the authoring
Git bundle and unique deployment archives in their ignored recovery locations.
The original publication manifest in `.local/recovery/` and commit
`f69d31708d87500f761b430de1a0113294ffb1d3` preserve historical source recovery.

Stop preview users before moving builds. Follow [scratch retirement](../../docs/WORKFLOW.md#scratch-workspaces).
The Survey's eye, trabecular-spacing and heart-applicability disagreements remain open.
