# Ultrasound Workbench

Use **Development** to inspect assets and their evidence, **Scanner** to review acquisitions and **[Guides](guides/README.md)** to teach a selected sequence. Local trials stay separate from the [GitHub PR that promotes a guide](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md).

## Development

After starting the [Development server](#build-and-serve), open the [local Workbench](http://127.0.0.1:8874/development/) to see which sweeps reuse a mesh and what the saved assessment supports for the selected sweep. The [pregnancy torso comparison](http://127.0.0.1:8874/development/assets.html?panel=review&batch=asset-reviews%2Fpregnancy-torsos-wave-5a%2Freviews.json&compare=1#sweep/pregnancy-early//torso/1) has three shapes and eleven separate teaching uses. The [right internal jugular vein review](http://127.0.0.1:8874/development/assets.html?panel=review#sweep/carotid-right//internal_jugular_vein_right/1) opens directly to its saved evidence.

- **Review** groups teaching uses by verified mesh digest and physical scale. Expand a group or step through one use at a time. Each use retains its exact export, task, frame and witness. Compare keeps one physical scale across the shapes. The centered overlay aligns bounding-box centers. Read any recorded substitution evidence before drawing conclusions about reuse across stages.
- **Assets** opens a governed owner, revision, export and its declared uses. Follow the links to the recipe, exact acquisition and saved comparison where supplied. Case-local models and unmet geometry requirements stay visible in the same inventory.
- **Coverage** follows the verified Wave 5 checkpoint. Standalone sweeps meet the gate, need task assessment, or have structural gaps. Approved exceptions name the part, reason and approver. Worked, duplex and standalone cardiac have their own wave denominators.

Use **Standalone sweeps** for motion, matched B-mode frames and cardiac playback. **Worked tours** opens the saved visits. **Carotid duplex** appears when the release includes it. For a batch, use the [offline comparison deck](../../experiments/ultrasound-sweep/README.md#review-a-renderer-change). Its keyboard controls, marks and private notes work without a running server.

Review is read-only. The [ultrasound teaching contract](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review) defines the assessments. The [sealed review packages](../../experiments/ultrasound-sweep/development/asset-reviews/) retain their authored paths and evidence.

## Regional scanner

Version 1 studies open at their saved presets. For sweep playback, [prepare a version 2 study](#prepare-a-guided-study). Scanner and Guides share [station selection](app/src/regional-sweep.ts) and [scan rendering](app/src/regional-scan.ts) for all nine regions. Only Scanner exposes the four exploratory controls alongside the 116 standard presets.

## Open a prepared Workbench on macOS

After building the viewer, double-click [launch.command](launch.command) for the adopted v0.2 qualification report or [launch-v03.command](launch-v03.command) for the combined v0.3 scanner. The scanner opens the saved 4 MHz four-chamber scan. Use **Focused view** for a closer look or adjust **Frequency** in the console. Both sessions are read-only. Stop the server with Control–C.

Keep the local installation in ignored `.local/ultrasound/`. Use `WORKBENCH_DATA` or `--data` for a different regional installation root. Keep disposable review forks and captures under `.artifacts/`. Neither directory belongs in a public build.

| Directory | Purpose |
| --- | --- |
| `guides/inputs`, `guides/study`, `guides/filling` | [Verified teaching inputs](guides/README.md#build-and-serve) |
| `scanner/inputs`, `scanner/study` | Prepared review inputs and combined v2 |
| `replay/inputs`, `replay/baseline` | Prepared baseline inputs and the complete adopted v0.2 installation including licensed media |
| `replay/cardiac`, `replay/combined` | Sealed v1 studies for saved images and v2 regeneration |
| `development/` | Verified Development preview and player cache |

With both interfaces built and inputs installed, run each command in its own terminal. Use Ctrl-C to stop. Development runs only when needed.

```sh
sites/workbench/workbench guides
sites/workbench/workbench scanner
sites/workbench/workbench serve
```

### Prepare a guided study

The combined launcher reads `scanner/study`. From the repository root, use Node 24 and the repository Python environment. Run once with a fresh destination.

```sh
ROOT="${WORKBENCH_DATA:-$PWD/.local/ultrasound}"
uv run --offline --no-sync python -m sites.workbench.regional_study "$ROOT/replay/combined" "$ROOT/scanner/study"
sites/workbench/launch-v03.command --check
```

The [authoring command](regional_study.py) checks the source, copies verified payloads, adds orientation and [probe paths](author-sweeps.mjs), validates the complete manifest and installs a separate directory. Keep the sealed input for historical replay. The v2 copy excludes prior images, campaign opening images and unused issued anatomy controls. It preserves saved captures, shared meshes and every active preset. For an older local v2 installation, build a new copy from its sealed v1 source and check the digest before switching directories. The [study pins](app/src/guided-studies.json) bind the combined and [cardiac](guides/README.md#build-and-serve) builds independently. An upgrade does not transfer approvals, change the adopted baseline or generate new evidence images.

For each new sweep, the saved preset is frame 13 of 25. The builder samples a small elevational slide with tilt, projects onto that preset's own skin, checks bounds and coupling, and reduces travel or uses a stationary fan if needed. Each frame is rendered from the original volume. The two registered fetal paths retain their 49 and 41 stations and original opening policies. These interpolated movements are local simulation exercises. They do not establish a clinically correct acquisition trajectory.

Use `--check` to verify the selected installation, inputs and viewer without opening a browser or listening on a port. Use `--no-open` to print the local address and run the server. Pass `--port` to reuse a specific loopback port. Set `WORKBENCH_PYTHON` to an installed interpreter with Pillow or prepare the offline uv cache with Pillow 13.0.0. A missing or mismatched study stops startup.

### Check both launchers

With a built viewer, Node 24, Playwright and Chrome, run `node sites/workbench/tests/prepared.mjs`. It starts both launchers on loopback, checks the accepted scans, selected settings and guided sweeps, then stops the servers. Set `WORKBENCH_DATA` for a separate prepared directory.

Add `--preview` to test authoring with `WORKBENCH_PYTHON` set to the project interpreter with Pillow. The check makes its own temporary fork inside this checkout’s `.artifacts`, adjusts gain, saves from the overlay and rejects a stale submission. It reopens the fork read-only, compares Standard B-mode bytes and removes the test directory. It accepts no existing preview or server address.

## Read-only qualification

Run `qualification report` to print the full JSON report or select a Protocol View with `--view`. Run `qualification serve` to inspect the same snapshot in the read-only viewer. The launcher prints a loopback URL. Restart it to pick up changed evidence.

Use Python 3.12 with the project installed. Set `WORKBENCH_PYTHON` to an interpreter with Pillow for mounted evidence. A trusted local lesson checkout can be used directly as `INPUTS`. To work independently of that checkout, prepare a new directory from it first. The public repository does not include the source catalog or private decisions.

```sh
# Choose one command and an unused local output path.
sites/workbench/workbench prepare --inputs "$SOURCE" --output "$INPUTS"
sites/workbench/workbench prepare --inputs "$SOURCE" --output "$INPUTS" --baseline "$BASELINE"
```

The first command copies the live lesson definitions, required aliases and overlays, scope documents and locked viewer files. It is sufficient for the unmounted report and a separate scanner study. The second also checks the adopted installation and includes the issued index, measurement verifier sources and local decision records. Keep that directory private. Neither command copies scans, regional volumes or the compiled application. Keep the separate installation for baseline replay.

Use a source with the authored catalogs under `lessons/ultrasound-anatomy`, the viewer files below and, for baseline replay, the original verifier sources under `experiments/ultrasound-sweep/volumetric`. Preparation checks the staged inputs before installing them. It refuses existing destinations. Prepare a new directory to pick up a catalog or decision change.

```sh
sites/workbench/workbench qualification report --inputs "$INPUTS" --view "$VIEW"

# Build the viewer in this checkout with Node 24 before serving.
npm ci --ignore-scripts
npm run workbench:check
npm run workbench:build
sites/workbench/workbench qualification serve --inputs "$INPUTS" --baseline "$BASELINE"
sites/workbench/workbench qualification serve --inputs "$INPUTS" --volume "$STUDY"
```

The server loads the app and build receipt from this checkout’s `sites/workbench/app/dist`. Keep the locked viewer dependencies at `$INPUTS/sites/anatomy-gallery/.local/recovery/viewer-inputs`. The server checks the application receipt, viewer bytes and mounted renderer before listening.

- With no mount, the report describes the current catalog with no selected scans.
- Set `BASELINE` to the adopted installation to replay its selected scans and rulings. Both commands accept `--baseline`.
- Set `STUDY` to a separate regional bundle to inspect it in the scanner. This mode keeps the qualification report unmounted and does not transfer baseline rulings.

These commands cannot save a scan, submit a ruling or change the adopted installation.

To check the mounted baseline, serve it with `--baseline` and run `node sites/workbench/tests/qualification.mjs "$URL"` with the printed URL, Playwright and Chrome. For each Protocol View with an existing G8 pass, the test checks the displayed settings and compares the Standard B-mode replay with the verified saved scan. It keeps scan bytes in memory and records no rulings.

To compare the two versions, serve the adopted installation with `--baseline` and the sealed study separately with `--volume`. Run `node sites/workbench/tests/selected-settings.mjs "$BASELINE_URL" "$STUDY_URL"` with the printed addresses in that order. This checks the saved presets and rerenders the three accepted pilot settings in the candidate engine, including the selected renal variant. It compares the images in memory. The decisions stay attached to the original evidence.

To test Scanner, serve the upgraded v2 study with `--volume`. With Playwright and Chrome available, run `node sites/workbench/tests/fidelity.mjs "$URL" "$NEW_OUTPUT"` with a fresh private output directory. The [diagnostic harness](tests/scan-comparison.js) runs in a separate canvas in that test page. It checks the four-chamber and femur views at 4 and 7 MHz with both windows, records GPU timing where available and verifies that the visible saved scan stays unchanged. The harness and its [expected images by digest](tests/comparisons.json) stay out of the player.

Run `node sites/workbench/tests/probe-sweep.mjs "$URL"` against each study. On a sealed v1 source it checks saved images and the absence of playback. On v2 it verifies the 49 chest and 41 pelvic stations in order, reduced-motion opening, full-sector and close-up views, return to the saved preset and resource release. Run `node sites/workbench/tests/regional-sweeps.mjs "$URL"` on v2 to replay every sweep and compare each interpolated target with its saved B-mode.

## Fork the baseline selection

Use the baseline inputs and adopted installation from above. Choose an unused path inside this checkout’s ignored `.artifacts` directory. Keep the fork private.

```sh
WB=sites/workbench/workbench
PREVIEW=.artifacts/workbench-previews/practice
"$WB" qualification fork --inputs "$INPUTS" --baseline "$BASELINE" --preview "$PREVIEW"
"$WB" qualification report --inputs "$INPUTS" --baseline "$BASELINE" --preview "$PREVIEW" --only-blocking
```

The [fork](preview.py) copies the selected Standard scans and their capture ledger. Reopening verifies the original ledger prefix against the installation and checks each selection against the current lesson. It reuses the volume and reference media read-only. The preview has no authority to carry over pilot approvals, issue rulings or replace the baseline. A separate v0.3 study cannot be used as a fork.

### Allow candidate saves

Serving the fork is read-only by default. Start a separate authoring session explicitly.

```sh
"$WB" qualification serve --inputs "$INPUTS" --baseline "$BASELINE" --preview "$PREVIEW" --author
```

Open an active Protocol View and choose **Replay scan** to start from the selected settings or **Open scanner** to adjust the acquisition. **Save candidate** always records Standard B-mode, even when inspecting an overlay. Workbench returns to the view and confirms the saved selection. Reopen **Replay scan** to inspect it.

Only this session accepts a same-origin Standard scan at `/api/volumetric/candidate`. The server checks the latest selection and lesson binding before appending a receipt. A second tab with outdated settings must reload first. Both the report and export read the current fork. Rulings stay disabled.

## Find unresolved checks

Use `--view` for one Protocol View and `--gate` for one gate. The report evaluates the full snapshot first. Filtering keeps the snapshot and selected capture identities. JSON is the default. CSV includes one row per check.

```sh
WB=sites/workbench/workbench
"$WB" qualification report --list-checks --gate G6
"$WB" qualification report --inputs "$INPUTS" --baseline "$BASELINE" --only-blocking --csv
"$WB" qualification report --inputs "$INPUTS" --baseline "$BASELINE" --view carotid-normal--right-cca-gray --gate G6 --strict
```

With `--strict`, unresolved selected checks exit 1 after printing the report. Passing, exempt and inapplicable checks do not block. Invalid requests exit 2.

## Build and serve

To open an already verified build, run `sites/workbench/workbench serve` from the repository root and follow the printed [Development link](http://127.0.0.1:8874/development/). Press Ctrl-C when finished. Guides and Scanner run independently.

For a refresh use Python 3.12 with the installed `med-assets` package and Pillow, plus Node 24 and Playwright. Set `WORKBENCH_PYTHON` to that interpreter when needed. The browser checks accept `MODEL_SURVEY_PLAYWRIGHT_MODULE` and `MODEL_SURVEY_BROWSER` for external installations. The [replay environment](../../experiments/ultrasound-sweep/README.md#replay) also supports regenerating the underlying acquisitions.

From the repository root, select a packed release with its independently recorded manifest SHA-256 and the matching committed Wave 5 checkout. The builder verifies the release, current pins and reviews, and every Worked route.

```sh
sites/workbench/workbench build "$GALLERY_RELEASE" --manifest-sha256 "$MANIFEST_SHA256"
sites/workbench/workbench serve
# In another terminal
sites/workbench/workbench check
sites/workbench/workbench check-assets
```

`check` exercises the refresh browser gates. `check-assets` runs the full regional Assets regression against the served build. Both accept a base URL and the optional `WORKBENCH_SCREENSHOT_DIR` environment variable.

For a Development refresh, run `sites/workbench/workbench build` to reuse the verified release receipt. Later wave checkpoints require the matching release and digest. The header identifies the served source revision, player manifest and Wave 5 checkpoint. The working-tree marker covers the build code, shared player package, lesson visit inputs, study illustrations and specific asset records and recipes used by the builder. The build's `source.json` lists those modified input paths. A newer committed campaign checkpoint is visible after reload.

Use current case, chapter and part IDs for Assets bookmarks. Old display names no longer redirect.
The [earlier case findings](../../records/campaigns/repository-compaction.md#historical-review-retirement) belong to the original recipes. Their scores do not apply to the current player.

Study assembly and Workbench refresh stage only images named by retained reviews.
Restore the [two Wave 5A collections](../../transport/collection-archives.json)
to the local review cache before rebuilding.

```sh
for collection in gallery-replay-and-wave5a-06 gallery-replay-and-wave5a-07; do
  uv run python transport/tools/restore_collection.py "$collection" --output .artifacts/ultrasound-review-cache || break
done
```

For an offline restore, add `--from-zip` with the matching verified ZIP.
Metadata verification reads the pinned member manifest in Git and
runs without the cache. Builds that display the witnesses require their verified
bytes.

On macOS, a successful refresh keeps one pristine player export under the output directory's `.player-cache`. Refreshes with the same manifest clone that export into a private build tree and verify its files. A new manifest or a damaged cache triggers a fresh export. The cache can be removed when no build is running.

The on-demand server binds to loopback on port 8874. It routes the standalone player to local comparison images and the packed Worked, cardiac and duplex players. The release stays unchanged. The build stages a candidate, runs the browser checks, then atomically replaces the `current` link under `.local/ultrasound/development/`. A failed refresh leaves the available builds intact. A successful refresh keeps the current build, the previous current build as rollback, and builds linked by other files under the output directory. A top-level reload follows the current build. Imports and subframes resolve against their pinned build while that build is retained.

## Worked coverage

Coverage opens each canonical Worked visit at its registered frame and labels held chapters as ordinary playback at their saved frames. The standalone scope rows link to any duplex and cardiac indexes included in the canonical release. The [Wave 5B closeout ledger](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) records the inherited use and hold scopes.

See the [Worked slicer](../../experiments/ultrasound-sweep/worked_slicer/README.md) for assembly and verification.

## Source boundaries

The [snapshot](ultrasound/snapshot.py) joins verified delivery inputs into the Workbench inventory. It resolves exact mesh identities and keeps saved playback addresses separate from review evidence frames. The [AssetKit ultrasound modules](../../src/assetkit/ultrasound/) read declarations, verify the canonical Worked scope and assemble the inventory from declared case evidence. Lesson declarations own the use and placement, and the [campaign](../../records/campaigns/ultrasound-refinement/wave-5a/README.md) owns wave scope and exceptions.

The [Workbench builder](build.py) stages the frontend and writes the final inventory for the `/development/` routes after verifying the Worked playback bytes. The Wave 5B batch gates recorded the 15 former source compatibility links separately from the 85 frozen Worked inputs. Worked packaging excludes Development files, and its replay verifies the frozen player routes.

Refresh generates no clips or review decks. [Renderer review and optional captures](../../experiments/ultrasound-sweep/README.md#review-a-renderer-change)
