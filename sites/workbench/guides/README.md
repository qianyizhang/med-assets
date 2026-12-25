# Ultrasound Guides

For a selected release candidate, private rehearsal or delivery measurements, use the [packaging SDK](../delivery/README.md).

Explore four pregnancy stages and the adult abdomen, heart, breast and axilla,
carotid and thyroid in one read-only player. The [glossary](../../../GLOSSARY.md#ultrasound-acquisition)
defines scan region, guided action, guide step, Protocol View and sweep.

[Promoting a guide](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) requires an explicit GitHub PR. Local review sessions never change the teaching selection.

## Try a guide

Choose the region and guide in the left sidebar. Each region remembers its
last stop until reload. A link such as [adult heart](http://127.0.0.1:8866/#heart/0/0)
opens a guide at the indicated position. A reload restores the stop and
its original settings.

Select **Prototype** beneath Ultrasound in the expanded sidebar for the [known limitations](../../../docs/ultrasound/README.md#known-issues-and-the-v11-target). Each entry links to the affected stop. In a portable build this panel also links to the Three.js license and model notices. Close with Escape to keep the current view.

Use a current desktop browser with popovers, deflate decompression, WebGL 2 and floating-point texture support. A limited graphics device may open some regions but lack the texture capacity for others. Choose a smaller region using the sidebar or switch computers. Use HTTPS for hosted copies and loopback for the local installation.

## Languages

Choose **中文** or **EN** in the header. A URL with `?lang=zh` or `?lang=en` takes precedence over the project index preference. Put the query before the stop fragment, for example [the Chinese heart guide](https://qianyizhang.github.io/med-assets/?lang=zh#heart/0/0). Search by English or Chinese name in the anatomy panel. Keyboard shortcuts keep the same keys.

When adding a lesson, keep the original IDs and English routing data in [guides.js](guides.js). Translate the guide, each station and any limitation in [lessons-zh.js](lessons-zh.js). The same preset can teach several tasks, so the translation key includes the station label. Use [messages.js](messages.js) for controls, status and named parameters, [anatomy-zh.js](anatomy-zh.js) for model roles and tissue names, and [references-zh.js](references-zh.js) for exact published notes. Keep the small initial loading strings in the HTML usable before the module arrives.

Run `node --test sites/workbench/tests/guides.test.mjs` from the repository root. The [selected build](../delivery/README.md#build-the-release-candidate) checks vocabulary against the real packs. Its browser rehearsal switches languages at every stop and checks the scan and URL. Recheck direction, laterality and visibility caveats whenever the English source changes.

## Control the scene

The highlighted tool says what a drag will do anywhere on the canvas.
Click the tool menu or press a key once, release it and drag. The selection
stays active across drags. If you change tools during a drag, the new tool
takes effect on the next drag. Changing learning mode or region selects
its default tool. Press **?** for help.

| Press once | Effect |
| --- | --- |
| C | Orbit around the center marker in screen coordinates |
| P | Pan the camera and move the orbit center |
| M | Slide from the current skin contact |
| T | Tilt vertically or rock horizontally |
| R | Rotate the probe with a horizontal drag |

Right-drag or Alt-drag temporarily orbits. Shift-drag or middle-drag
temporarily pans. Scroll to zoom. With the canvas focused, use the arrows for small steps.
Click the inset to swap the body and anatomy views. Each keeps its own
orbit, zoom and pan. Swapping leaves the probe, image and drag tool alone.
The guide can change the saved probe pose. Its detail camera reframes
when the guide moves to another fetal area.

The overview and skin grid use the orientation stored in the region. The
[scanner and guide camera](../../../packages/ultrasound-runtime/regional/regional-camera.ts) share the same
patient axes. The cardiac region uses the headward axis of paired rib
centers and the front facing the costal cartilage. All scan poses, meshes
and fields remain in their native registered coordinates.

## Study a view

- **Watch** starts at a saved view. Play or scrub through the local slide or
  fan. Each marker names a stop and a gap marks a separate acquisition.
  The two registered fetal paths also have named intermediate landmarks.
  The pulmonary fork remains a separate saved plane. The frame counter
  refers to the current sweep. Opening a linked stop preserves its position.
- **Match angle** introduces one angular offset. Use the drag hint to match
  the simulated target within 2° on the beam and width axes. **Show target**
  returns to the saved pose. This checks positioning only. Choose **Clinical** to compare an independent scan, **AI illustration** for
  a generated example where available, or **Anatomy** for the live tissue slice.
  The saved simulation stays under **Target** during angle practice.
- **Explore** opens the body with the probe at its current pose. The detail
  view tracks the center of the live scan window. The grid marks the sampled
  skin. Sliding stops at its boundary. Press **F** to toggle **Follow skin**
  and **Fixed in space**. This changes how the next slide turns the probe.
  Open the orientation control for exact angles. Reset clears manual angles.
  **Resume guide** restores the saved stop. Comparisons stay anchored to the selected stop.
- **Anatomy** shows the tissue slice. Color denotes model labels. Blood
  space can represent multiple vessels or chambers. In the fetal heart,
  compare ejection and filling. The first use of **Filling** or **Alternate valve positions**
  loads the alternate field and valve surfaces. If loading fails, ejection
  stays available and you can retry the same control.
  In the adult heart, the phase menu switches
  between saved anatomical configurations at the same probe pose.

Each stop uses a cue authored for Guides. Compare landmarks and probe orientation.
Examples of anatomical variation are for identification only. **AI illustration**
shows an OpenAI-generated teaching image with a permanent banner. It cannot
establish patient findings, acoustic fidelity, size, side or probe angle. In the release candidate, open the enlarged comparison for publication, adaptation and license details. AI credits identify the conditioning sources. When both options are available, Clinical opens first. At the four illustration-only stops the labeled illustration opens first. Anatomy remains available throughout and replaces a failed image.

The local candidate uses synthetic fields. Independent source images can differ
in subject, phase, cropping and orientation. Click a reference to compare
and read the credits. The controls do not simulate continuous cardiac
motion, blood flow or measurements.

## Build and serve

Use the repository root, Node 24 from `.nvmrc`, Python 3.12 and uv.
A source-only checkout builds the interface. The read-only server also
needs the registered data described below. Keep these inputs outside Git.

```sh
npm ci --ignore-scripts
uv sync --locked
npm run workbench:build
```

For an [installed local Workbench](../README.md#open-a-prepared-workbench-on-macos), run `sites/workbench/workbench guides`. Both screens use the same [v1 installation](../README.md#prepare-a-guided-study). For a separate guide installation, use the following layout.

Set `GUIDE_DATA` to the absolute path of an authorized local data directory.
The server reads four subdirectories. If they already live elsewhere,
override any of them with `--inputs`, `--study`, `--filling` or `--media`.

| Directory | Required input |
| --- | --- |
| `inputs/` | The reference catalog at `lessons/ultrasound-anatomy/protocol-views/references.json` and the [locked viewer](../../anatomy-gallery/viewer.lock.json) build files under `.local/viewer-inputs/vendor/build/`. |
| `study/` | The cardiac version 2 volume matching the [guided study pin](../../../packages/ultrasound-runtime/regional/guided-studies.json), including every payload named in its manifest. |
| `filling/` | The matching cardiac control with `filling.json`, the chest field and valve meshes, pinned in [the selection](../../../packages/ultrasound-runtime/regional/guided-studies.json). |
| `media/` | 83 clinical files by digest and, when present, the pinned `illustrations.json` and its 16 bannered PNGs. Clinical terms are separate from the code. |

The [selection](../../../packages/ultrasound-runtime/regional/guided-studies.json) pins the study, filling control, renderer, reference metadata and ordered teaching content. The 89 primary bindings include three mismatched examples. The server verifies the original bytes and excludes those three from the clinical routes. Four more stops use Anatomy only. Fetal pelvis omits the comparison at both ends and retains it at the center. The lengthwise aortic sac and apical short-axis stops also omit their comparisons. The [release candidate](../../../docs/ultrasound/README.md#teaching-freeze) uses a smaller, independently pinned comparison set.

For a copy of the `811eb05f` inputs, update the `license` and `licenseUrl` fields for `research:aortic-screening-30` and `research:aortic-screening-48` in the private reference catalog to match the [corrected source](../../../experiments/ultrasound-sweep/research/aortic-screening.json). Use a separate copy to preserve rollback. Verify the catalog with the launch check below.

The optional illustration manifest maps exact preset IDs to image digests. The selection pins the whole file. A missing or changed declared image stops launch. Earlier private packages without the manifest retain clinical and anatomy comparisons.

```sh
uv run --offline --no-sync python -m sites.workbench.guides --data "$GUIDE_DATA" --check
uv run --offline --no-sync python -m sites.workbench.guides --data "$GUIDE_DATA" --port 8866
```

The check verifies the compiled app, viewer, study, filling control and
reference bytes without listening on a port. Open [the local player](http://127.0.0.1:8866/)
and stop the foreground server with Control–C. Use `--port 0` to print an
available loopback URL. Use `--build` for an alternative compiled app.

The [guide catalog](guides.js) presents the 116 standard presets.
The [Workbench scanner](../README.md#prepare-a-guided-study) also exposes
four exploratory controls. The version 2 study supplies all sweeps, including
two tracks from the [authoring registry](../../../packages/ultrasound-runtime/regional/probe-paths.json).

The offline gate runs the [source-only catalog checks](../tests/guides.test.mjs)
and compiles this player without private data. For playback verification
with Chrome and Playwright configured as for the Workbench tests, run
`node sites/workbench/tests/guides.mjs http://127.0.0.1:8866/`. The test
interrupts one load in its own browser, checks recovery, free manipulation,
phase changes, return to the guide and reference availability, then
compares both complete ordered B-mode sequences with Workbench.

## Review every stop privately

Run the [deck capture](../tests/teaching-deck.mjs) on a running local candidate with the same browser configuration. Choose a new private folder inside the checkout. Keep the resulting HTML and its adjacent files together.

```sh
node sites/workbench/tests/teaching-deck.mjs http://127.0.0.1:8866/ "$OUTPUT"
node sites/workbench/tests/teaching-deck.mjs --render "$OUTPUT"
```

The first command captures actual displayed stations, nearby cuts, tissue layers and available comparisons. The second reuses the pinned captures. An optional local `review.json` maps guide fragments such as `#first/1/0` to the preset `id`, `cue` and `scanSha256` plus optional `attention` notes and a `review` finding from the independent pass. The [issue list](known-issues.json) supplies the known limitations and the checks for closing them. Use `archives.json` in the output folder for [earlier deck snapshots](../../../packages/review-deck/README.md#input-contract). A `draft` or `mismatch` image uses a [deck image record](../../../packages/review-deck/README.md#input-contract) with its digest. These private examples are never installed by the deck. Marks are triage only. Keep exact acceptance and exceptions in the promotion PR.
