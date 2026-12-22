# Anatomy Gallery

[Public Site](https://med-assets-model-survey.landy123007.chatgpt.site/) ·
[Public asset index](https://med-assets-model-survey.landy123007.chatgpt.site/assets/index.json) ·
[Changelog](changelog.md) ([Site endpoint](https://med-assets-model-survey.landy123007.chatgpt.site/changelog.md))

- **Model Survey archive** · The dated catalogue records 62 asset families, 31 products and 141 GLB paths at `e63006dca598031d58bdf66485fed24a24194558`. 92 preview rows use 153 image pairs. Asset directories and review records own current status. Fetus is recipe-only, the FDI31/46 pilot preview is FDI31, and neutral renders remain unreviewed.

Use the [Gallery authoring guide](../../docs/gallery/README.md#author-a-gallery-entry) to add a Library record, lesson, comparison or Stage view.
See [release versioning](../../docs/gallery/README.md#release-versioning) for product versions, Site builds and the 1.0.0 acceptance scope.

## Gallery entry points

The public Site opens on the Anatomy Gallery landing page. Asset Library opens its searchable list, and Use Cases leads to the teaching collections, Lessons and Experiments & Archive. The frozen 0.2.0 rollback (Site build 10) opens directly on Asset Library. Its list, tree and cards share metadata, filters and rating-aware sort. Body Systems opens an eleven-system teaching collection under Use Cases. The s1233 adrenal study runs through Use Cases, Compare and 3D Stage. The separate BodyParts3D review opens in Compare and returns to the selected family. Head & Neck uses retained salivary views in Use Cases and Compare and links the two exact r02 exports in Library. Airway Review opens the nasal, tracheal and bronchial studies. Its local first-fork teaching stop opens r15 and links the original r13 comparison. Old family bookmarks remain available. Use [AssetKit](../../src/assetkit/README.md#quickstart) for current inventory and gaps. See the [canonical routes and API](../../docs/gallery/routes-and-api.md). The [publication record](snapshot-reference.json) identifies the live Gallery and its rollback point.

Use Cases also opens the bilingual oral-spaces cutaways and four regional locators. The local preview serves their owner-held WebPs and retained PNG fallback through the asset index. Each regional stop links the exact source GLB, and the oral lesson links the original vectors. See [Head & Neck](../../docs/gallery/use-cases/head-and-neck.md) and [Regional locators](../../docs/gallery/use-cases/regional-locators.md).

The Gallery also opens the three bilingual pathway diagrams and the interactive dental arch. Experiments & Archive contains the dental film and shot studies. The kidney outline trial closed without adoption. Its [review record](../../reviews/kidney_left/2026-10-30-location-prototype/README.md) preserves the controls. The [collection ledger](../../records/work-items/items/AG-GAL-013-reconcile-gallery-coverage.md#collection-ledger) records the collection destinations and the public Head & Neck and Airway handoffs.

### Ultrasound Anatomy

Open **Use Cases → Ultrasound Anatomy** and choose a named view. The candidate includes all 28 standalone sweeps and the original fixed gallbladder exercise. A sweep links to each native export in its 3D scene. From **Asset Library**, search for an anatomical model, exact export path or SHA-256, then follow its sweep links. The HRA breast family links to its adapted ultrasound exports. The stage-specific pregnancy entries identify their modeled subject and their source revisions.

The [retained acquisition package](../../experiments/ultrasound-sweep/gallery-discovery/README.md) supplies the source playback inputs. Run the [packed preview](#restore-and-build-locally) for the Gallery or [export the portable player](#recover-a-release-or-export-the-player) for a static HTTP server. The [discovery work item](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/AG-GAL-032-ultrasound-asset-discovery.md) records the approved grouping and holds.

Open **Worked exams** in the same collection to browse the 32 visits by exam family. Each tour has named chapters and links to the worked findings and report. The [worked-exam package](../../experiments/ultrasound-sweep/gallery-worked/README.md) adds playback under `/ultrasound-player/worked/` to the same digest-bound Worker manifest. The local candidate serves both players with the study server stopped. Restricted acquired comparisons appear as citations.

The local Wave 5 candidate also links bilateral carotid duplex and adult echocardiography from the Worked index. The [combined closeout](../../records/campaigns/ultrasound-refinement/wave-5-closeout.md) pins those standalone routes and the retained Wave 5B rollback.

### Ultrasound Development

**Use Cases → Ultrasound Anatomy → Development** shows independent reviews of sweep refinements and worked-chapter anatomy companions, including held trials. Open a card for its views, review and exact mesh downloads. The chapter counter counts distinct worked chapters with native runtime pins against the 410 audited chapters. Several chapters can use one asset. Savings count each selected previous/current sweep export pair once. The cards work with the study server stopped. [Wave 2B ports and chapter decisions](../../records/campaigns/ultrasound-refinement/wave-2b/README.md) · [Pancreas 3D orientation and held scan-section claim](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md)

To add a card, place a `gallery-card.json` beside its workbench `reviews.json`, pinned `measurements.json` and WebPs. Use a unique slug, an exact native export reference and a case, chapter and part selector. Set `adopted` when the chapter has an exact runtime pin. For an added companion, set `previousSweep` to null in the measurements and list additional reviewed ports from the same package under `companionExports` in the card. List the lead figure first, followed by the witnesses to show under the disclosure. The build discovers these declarations and generates `ultrasound-progress/index.json`, with each card's record and payloads in its slug folder. [Right kidney declaration](../../experiments/ultrasound-sweep/development/asset-reviews/kidney-wave-1b/gallery-card.json)

### Files in the imported atlas packages

The Static Cardiac Atlas entry attaches the ten RAS-mm STL exports and editable Blender file to its [static ED delivery](../../docs/gallery/routes-and-api.md#page-links). The original **All indexed files** disclosure is available on the family overview. For the original texture study, use the [UV layout replay](../../transport/README.md#uv-layouts), [texture maps](../../heart/Cardiac_Atlas/textures/), [normal-map measurements](../../heart/Cardiac_Atlas/textures/Normal_QA.json) and [diagnostic render recipe](../../heart/Cardiac_Atlas/render_normal_diagnostic.py). The imported guide’s render paths refer to its original distribution.

The Breathing collection includes the editable assembly and the authored diaphragm clip. The [replay recipe](../../body/breathing/README.md#replay-and-verify) regenerates the ten organ clips from Workshop meshes and checks them against the [animation manifest](../../body/breathing/animation-manifest.json). Keep the [attribution](../../body/breathing/NOTICE.md) with the clips.

### Static opaque heart exterior

Search for **Cardiac opaque exteriors** in the candidate Gallery to open static r02. **Inspect in 3D** opens the exact model with individual structure selection. **Exact exports** offers the pinned GLB download. The [source recipe](../../heart/exterior-presentation/README.md) generates the old static and animated exterior views on demand. The [r02 package](../../heart/exterior-presentation/r02/README.md) owns replay and recovery. The [publication record](snapshot-reference.json) owns the live release.

### First bronchial fork

From **Use Cases → Airway Review → Trace the first bronchial fork**, select **Inspect in 3D** in the candidate build to load the faired r15 at the central Y. The [r15 package](../../models/bronchial_tree/exports/first-fork-fairing-r15/README.md) owns replay. Revision history retains the r14 distal simplification and r13 source comparison, including their exact downloads and saved Stage presets.

## Owners

| Path | Purpose |
|---|---|
| `app/src/content/`, `app/src/theme.css`, `app/tests/` | Gallery interface, theme, R2 delivery and tests. |
| `app/.openai/hosting.json` | Existing Site identity and DB/BUCKET bindings. |
| `framework.lock.json` | Pinned external framework and frozen ZIP URL/size/hash. |
| `viewer.lock.json` | Official Three.js r180 module and MIT license URLs, sizes and SHA-256 values. |
| `snapshot-reference.json` | `livePublication` binds the current product release to its Site build, HTML, snapshot and API response. `previousChangelogPublication` pins the build 15 rollback. `previousPackedPublication` pins build 14 and its pack archive. `frozenV10Publication` and `surveySeedPublication` retain the earlier rollback and recovery pins. |
| `tools/` | Seed recovery, local preview and framework assembly. |
| [Transport tools](../../transport/tools/) | Seed and collection restore, delivery manifest preparation, fetch and upload. |
| `.local/publication/` | Ignored publishing Git checkout; retain its remote ancestry. |
| `.local/gallery-candidate/` | Default location for the candidate preview and browser checks. Bootstrap assembles the generated project from the `app/` overlays. |
| `.local/recovery/` | Pinned viewer inputs, original snapshot and framework recovery ZIP. |

- **Asset bytes** · [Public downloads and R2 migration](../../transport/README.md).
- **Delivery index** · [The source index](app/src/content/assets/delivery-index.json) declares the public asset routes. Assembly writes a byte-identical `r2-trial.json` in the generated project for the protected Worker imported from the pinned framework.

## FDI31 prepared specimen

The [FDI31 entry](https://med-assets-model-survey.landy123007.chatgpt.site/?view=1#swirendo_fdi31)
opens the Library specimen with its preview, review, limitations and Balanced GLB.
The download checks the published manifest and verifies the file size and
SHA-256 before saving. The card also links to the GitHub export.

The former standalone focus review was handed off to Gallery in public version 7 on
2026-11-19. Its archived deployment was `appgdep_6afea201fdb4819185df77820acaa74a`
at source `75c28214f68cec33cf7a83abcab7bcdcee2d543a`. The original review and
its evidence remain in [the specimen package](../../reviews/swirendo_fdi31/2026-10-28-balanced-focus/README.md).
The [November 19 publication and recovery pins](snapshot-reference.json) bind
the release that passed Chrome readback for the index, Balanced GLB and framework ZIP.

## Restore and build locally

Run the [bootstrap](tools/bootstrap.py) from the repository root with Python 3.12, uv, Git, Node 24 and npm. Hydrate the tracked media, [restore the editable Blender sources](../../transport/README.md#editable-blender-sources), [restore the archived models](../../transport/README.md#on-demand-gallery-revisions) and [restore the exact original image cache](#restore-original-review-pngs) when needed. Follow the restore instructions for the [standalone sweep packs](../../experiments/ultrasound-sweep/gallery-discovery/README.md#restore-the-playback-packs) and [worked-exam packs](../../experiments/ultrasound-sweep/gallery-worked/README.md#restore-the-playback-packs). Supply the frozen ZIP from the [framework lock](framework.lock.json) if the pinned framework checkout or Survey seed is missing.

```sh
uv run python sites/anatomy-gallery/tools/bootstrap.py \
  --backup "$SURVEY_BACKUP_ZIP" --output sites/anatomy-gallery/.local/gallery-candidate
node sites/anatomy-gallery/tools/preview_gallery.mjs sites/anatomy-gallery/.local/gallery-candidate 8858
```

Use `--offline` for subsequent fresh outputs with the pinned viewer files, npm packages and uv wheels already available. Bootstrap verifies the local framework commit, tree, runtime manifest, Site bindings and seed identity on each run. The first run can fetch the pinned Three.js files and MIT license, install the lockfile's npm packages, and fetch the exact Pillow versions. A build appears at `--output` after protected runtime verification and client compilation. For byte-for-byte rehearsal comparisons, prefix the bootstrap command with `env -u CODEX_SESSION_ID -u CODEX_THREAD_ID`. The pinned framework embeds a local chat link in the HTML when either variable contains a valid thread ID.

- **Framework and seed** · Bootstrap can use the existing `.local/publication` checkout and `app/src/data.json`, or recover missing inputs from the verified ZIP into `.local/bootstrap`. Supply another pinned checkout with `--source` and an exact seed or immutable snapshot with `--seed`. The restored Model Survey seed keeps its recorded bytes. The assembled app uses the Anatomy Gallery title.
- **Viewer inputs** · Bootstrap verifies the sizes and hashes in [the viewer lock](viewer.lock.json) from `.local/recovery/viewer-inputs/` by default. Use `--viewer-inputs` to point at another copy. To recover from a corrupt cache, restore into a fresh path with [the viewer command](tools/gallery_runtime.py) and use that directory.
- **Review displays** · [Display bindings](../../sources/display-derivatives.json) pin the original PNG and the lossless WebP at inspection resolution. Bootstrap verifies displays marked `outputTracked` against Git LFS. It generates the remaining displays with Pillow 11.3.0 and libwebp 1.5.0 or Pillow 12.2.0 and libwebp 1.6.0. The lossless WebP settings preserve exact decoded RGBA.

The candidate build writes the manifest and pack files below `release/`. The
generated Worker uses route, member and pack tables generated from that manifest under
`src/content/assets/`.
The preview verifies the local packs, then streams member slices using the same
route resolver as the Worker. The public asset index still owns upload
admission. The frozen v10 rehearsal reads its own recorded resources.

See [Library selections](../../docs/gallery/asset-library.md#making-a-release-selection)
and the [route and API contract](../../docs/gallery/routes-and-api.md).

### Packed ultrasound checks

The [Worked mesh reader](../../packages/ultrasound-runtime/worked-delivery/README.md) groups shared geometry during packing. The original model routes remain available. The test checks the pinned delivery and recovery from corrupt cached groups.

Build a fresh candidate with bootstrap. Compatible builds reuse verified packs and npm installs from `.local/build-cache/`. Each build checks its own dependency copy before Vite can write to it. Bootstrap rebuilds a missing or damaged npm seed from the lockfile. Use `--clean-build` for a fresh npm install and seal from pinned inputs. Set `MED_ASSETS_GALLERY_BUILD_CACHE` to one local directory to share the cache across isolated worktrees. The cache is local scratch and may be retired when its builders have stopped.

Set the browser environment from [Recipes and checks](#recipes-and-checks), then run the maintained ultrasound checks through a pinned loopback preview.

```sh
node sites/anatomy-gallery/tools/verify_packed_ultrasound.mjs "$CANDIDATE" "$MANIFEST_SHA256"
```

The command starts a disposable preview of the built app, checks the independent manifest pin, and stops the preview after the checks. For a custom slice probe, start the same server with `MODEL_SURVEY_MANIFEST_SHA256="$MANIFEST_SHA256" node sites/anatomy-gallery/tools/preview_gallery.mjs "$CANDIDATE" 8858` and use its loopback URL. See the [packed survey gate](../../docs/ultrasound/asset-map.md#inventory-replay-and-checks) for the corresponding inventory check.

### Recover a release or export the player

Use the SHA-256 in the release receipt. Follow the [Object Library archive
recovery procedure](../../transport/README.md#gallery-release-recovery) to
download and verify a published backup. To install or repair the release from
that verified directory, supply `--from`. The command checks the manifest and
every member slice. An interrupted restore can resume.

```sh
node transport/tools/gallery_release.mjs restore "$RELEASE" --manifest-sha256 "$RELEASE_SHA256" --from "$VERIFIED_BACKUP"
node sites/anatomy-gallery/tools/preview_gallery.mjs "$RELEASE" 8858
node transport/tools/gallery_release.mjs export "$RELEASE" --manifest-sha256 "$RELEASE_SHA256" --output "$PORTABLE"
python3.12 -m http.server 8859 --bind 127.0.0.1 --directory "$PORTABLE"
```

Open `http://127.0.0.1:8859/ultrasound-player/` for the standalone player or
`http://127.0.0.1:8859/ultrasound-player/worked/tours/` for the worked tours. The
export includes the shared runtime, credits and licenses. When preview logs a
missing or corrupt pack, run its restore command and retry the same route.

The [Library package declarations](app/src/content/gallery/library-packages.json)
record the Survey source revision and date for the catalogued families. Native
3D media entries select an asset, revision and export. Retained media entries
select a Gallery entry ID. [Candidate Library admission](#candidate-library-admission)
binds each selection to its file identity. The `deliveryOnly` flag omits the
archived Survey source link.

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
Use `tools/verify_release_builds.mjs` with the candidate and restored loopback
URLs followed by their project directories and the browser environment below.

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

A hydrated checkout supplies the retained kidney contact WebP. The separate [dental video-treatment experiment](../../experiments/dental-video-treatments/README.md) is available from its local reuse archive. The six Image 2.6 films use the existing [teaching backup](../../lessons/body-systems/README.md#restore-the-media). To restore only this study, from the repository root:

```sh
uv run python transport/tools/restore_collection.py teaching-media --subset dental-image26 \
  --from-zip .artifacts/recovery-cache/med-assets-teaching-c803735.zip
```

After restoring a film, select **Retry video** in the running preview. The preview serves those six MP4s only when local content matches the member digests. The Gallery uses its existing public delivery index for other media. Image 2.6 playback has a separate public delivery decision.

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

Repository-side preparation resolves [Library admission](library-admission.json)
against package declarations and accepted teaching evidence. Each governed row
pins an asset, revision and export ID with the SHA-256 and size. Each retained
row supplies a stable Gallery entry ID, disposition and evidence. The ledger's
path keys are issued delivery aliases. Keep an alias when its package moves.
The packer reads the current files from the prepared bindings while retaining
the public names and identities in the release.

The isolated Node compiler checks its routes, available downloads and
maintained assessment bindings against the generated
`teaching-inputs/assetkit-exports.json` and delivery indexes. The projection
binds the accepted assessment digest without changing the signed review.
AssetKit `impact` traces the governed refs to their Library routes. Those pins
carry zero runtime bundle weight.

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

| Goal | Acceptance |
| --- | --- |
| Stage packed payloads | Generate the manifest-pinned [transfer and backup inventories](../../transport/README.md#gallery-release-recovery). Probe for existing objects and reconcile conflicts before authorized writes. |
| Package custom Worker | Authorized Data/Sites publication from the generated project. Use `--source` without `--separate-data`. npm builds the client. Source packaging compiles the Worker. |
| Preserve live identity | Reconcile newer remote source. Retain Site/artifact IDs, public audience, owner environment, stored edits, DB/BUCKET and publishing ancestry. Append checked source and exact packaged output through the Sites helper. |
| Verify publication | Check the deployed revision and affected live flow. Apply [transport upload acceptance](../../transport/README.md#upload-acceptance) to uploaded assets. Update `snapshot-reference.json` with deployed identities. [Temporary upload closeout](../../transport/README.md#add-or-reverify-r2-copies). |

## Recipes and checks

Restore the fixed Survey seed through [bootstrap](#restore-and-build-locally).
Use [AssetKit](../../src/assetkit/README.md#quickstart) for current discovery.
The original Survey generators and viewer checks remain with their historical revision.

The browser checks use Playwright. Optional host overrides include
`MODEL_SURVEY_PLAYWRIGHT_MODULE`, `MODEL_SURVEY_BROWSER` and
`MODEL_SURVEY_PREVIEW_URL`. The Gallery browser runner prints results and saves
captures and any case receipts in case directories under `.artifacts/gallery-verification/`.
Set `MODEL_SURVEY_CAPTURE_DIR` for a dedicated run. Set `MODEL_SURVEY_APP_DIR` to the preview's generated app
directory when it differs from `.local/gallery-candidate`. The Library verifier checks the built catalog against current admission and
delivery records, exact downloads and retained rubric evidence.
The build assembles the dated pilot, owner-held `reviews/<asset>/<review>/teaching-assessment.json` files and the [current teaching assessments](../../reviews/teaching-assessments/current-assessments.json). Each current record pins its base assessment and carries accepted changes and reviewer attribution. The [maintained selections](../../docs/gallery/maintained-selections.json) bind each export and stable learner task ID to that accepted record. The [shared resolver](../../src/med_assets/teaching.py) supplies those records to the Gallery and [scorecard](../../records/campaigns/teaching-asset-review/current-coverage.md). Run `uv run assetkit review` from the repository root to print the generated Markdown to stdout. Its tracked destination is the [Teaching register](../../docs/gallery/maintained-models.md). Run `uv run assetkit review check` to validate all accepted tasks and verify the register and scorecard. Use the [promotion workflow](../../docs/guides/teaching-assessments.md) to update the accepted state.

Bind each review to the exact export's path, size and SHA-256. Use a local source path or HTTPS reference and give every reviewed image a digest and size. An optional `teachingView` selects one image for the learner. Preview verifies evidence bytes before delivery. An accepted local review can declare its exact `library/<family>/<revision>` route. Files that share a route keep their own tasks, views and scores. When a refinement candidate matches a maintained export in SHA-256 and size, the download uses that export's filename and verified bytes.

The [first target review](../../records/campaigns/teaching-asset-target.md), [reopened exemptions](../../records/campaigns/teaching-exemption-recheck.md), and [refinement review](../../records/campaigns/teaching-asset-refinement.md) retain the earlier decisions and comparison evidence. The [campaign record](../../records/campaigns/teaching-asset-review.md) links to the historical coverage audit.

The focused authoring run uses the same loopback runner as the full Gallery check. It exercises the real s1233 study through all four surfaces, including an unavailable comparison witness, the exact Library download, and a Stage shared view and its WebP.
Run the browser suites against the local candidate preview with hydrated media. The default run exercises authoring, collections and the shared ovary lesson. Selecting `collections` includes the ovary lesson. Archive playback requires the restored teaching-media selection. The lesson-plates case also uses `MODEL_SURVEY_PUBLISHED_PREVIEW_URL` for the restored v10 preview to check what is included there. The packaged family bookmark replay uses the exact public and a test origin in a disposable browser. Pass the packaged project directory to `verify_survey_bookmarks.mjs`.

```sh
python3.12 -m unittest discover -s tests -p 'test_model_survey_*.py' -v
node sites/anatomy-gallery/.local/gallery-candidate/scripts/verify-protected-runtime.mjs
node --test sites/anatomy-gallery/app/tests/r2-assets.test.mjs
node --test sites/anatomy-gallery/app/tests/fdi31-download.test.mjs
node --test sites/anatomy-gallery/tools/pack_gallery.test.mjs sites/anatomy-gallery/tools/worked_delivery.test.mjs
node --test sites/anatomy-gallery/tools/preview_gallery.test.mjs
node sites/anatomy-gallery/tools/verify_gallery.mjs --authoring
node sites/anatomy-gallery/tools/verify_gallery.mjs
node sites/anatomy-gallery/tools/verify_gallery.mjs --list
node sites/anatomy-gallery/tools/verify_gallery.mjs --suite catalog --suite scenes
node sites/anatomy-gallery/tools/verify_gallery.mjs --suite lessons --suite evidence
node sites/anatomy-gallery/tools/verify_gallery.mjs --case library
node sites/anatomy-gallery/tools/verify_gallery.mjs --all
```

## Retention

Keep the frozen ZIP and its delivery entry while the pinned framework or survey
depends on it. Keep source/data/license references, publishing history,
the authoring Git bundle and unique deployment
archives in the existing ignored recovery locations. The ZIP is never added to
Git. Historical source recovery also remains in the original publication manifest
under `.local/recovery/` and publication commit
`f69d31708d87500f761b430de1a0113294ffb1d3`.

Stop preview users before moving their directory. Review scratch renders/captures
by 2026-12-06; no background update or deletion is scheduled. Existing eye,
trabecular-spacing and heart-applicability disagreements remain in the survey
with proposed corrections; no anatomy/clinical/WebGL acceptance is implied.

Exercise the two bilingual ovary entries and image recovery with `node sites/anatomy-gallery/tools/verify_gallery.mjs --ovary` using the browser settings above. The [shared Cardiac Atlas](../../heart/Cardiac_Atlas_Animated/exports/shared-source-r01/) is exercised by the `refinement-scenes` case through both ordinary Library lessons.

Run `node sites/anatomy-gallery/tools/verify_gallery.mjs --case layer-lessons` with the browser settings above to exercise the six right-arm, salivary and pelvic tasks. It checks landmark marking, camera retention, exact-byte rejection, retry and usable answers with WebGL unavailable. Hydrate the [right-arm plates](../../lessons/right-arm-parts/plates/), [salivary plates](../../lessons/salivary-practice/plates/) and [pelvic plates](app/src/content/gallery/part-images/) before assembly.
