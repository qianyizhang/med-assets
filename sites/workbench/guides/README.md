# Guided ultrasound player

Explore four pregnancy stages and the adult abdomen, heart, breast and axilla,
carotid and thyroid in one read-only player. The [glossary](../../../GLOSSARY.md#ultrasound-acquisition)
defines scan region, guided action, guide step, Protocol View and sweep.

[Promoting a guide](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) requires an explicit GitHub PR. Local review sessions never change the teaching selection.

## Try a guide

Choose the region and guide in the left sidebar. Each region remembers its
last stop until reload. A link such as [adult heart](http://127.0.0.1:8866/#heart/0/0)
opens a guide at the indicated position. A reload restores the stop and
its original settings.

## Control the scene

The highlighted tool says what a drag will do anywhere on the canvas.
Click it to change tools or hold a key before dragging. The action stays
fixed until you release the pointer. Press **?** for help.

| Hold while dragging | Effect |
| --- | --- |
| C or right mouse | Orbit around the center marker in screen coordinates |
| Shift | Pan the camera and move the orbit center |
| M | Slide from the current skin contact |
| T | Tilt vertically or rock horizontally |
| R | Rotate the probe with a horizontal drag |

Scroll to zoom. With the canvas focused, use the arrows for small steps.
Click the inset to swap the body and anatomy views. Each keeps its own
orbit, zoom and pan. Swapping leaves the probe, image and drag tool alone.
The guide can change the saved probe pose. Its detail camera reframes
when the guide moves to another fetal area.

The overview and skin grid use the orientation stored in the region. The
[scanner and guide camera](../app/src/regional-camera.ts) share the same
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
  returns to the saved pose. This checks positioning only. The independent
  clinical image stays under **Reference** when available. Views without a
  paired or related source show the tissue slice.
- **Explore** opens the body with the probe at its current pose. The detail
  view tracks the center of the live scan window. The grid marks the sampled
  skin. Sliding stops at its boundary. Press **F** to toggle **Follow skin**
  and **Fixed in space**. This changes how the next slide turns the probe.
  Open the orientation control for exact angles. Reset clears manual angles.
  **Resume guide** restores the saved stop. The reference stays with that stop.
- **Anatomy** shows the tissue slice. Color denotes model labels. Blood
  space can represent multiple vessels or chambers. In the fetal heart,
  compare ejection and filling. In the adult heart, the phase menu switches
  between saved anatomical configurations at the same probe pose.

This prototype uses synthetic fields. Independent source images can differ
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
npm run guides:build
```

For an [installed local Workbench](../README.md#open-a-prepared-workbench-on-macos), run `sites/workbench/workbench guides`. Its licensed media comes from `replay/baseline/media`. For a separate guide installation, use the following layout.

Set `GUIDE_DATA` to the absolute path of an authorized local data directory.
The server reads four subdirectories. If they already live elsewhere,
override any of them with `--inputs`, `--study`, `--filling` or `--media`.

| Directory | Required input |
| --- | --- |
| `inputs/` | The reference catalog at `lessons/ultrasound-anatomy/protocol-views/references.json` and the [locked viewer](../../anatomy-gallery/viewer.lock.json) build files under `sites/anatomy-gallery/.local/recovery/viewer-inputs/vendor/build/`. |
| `study/` | The cardiac version 2 volume matching the [guided study pin](../app/src/guided-studies.json), including every payload named in its manifest. |
| `filling/` | The matching cardiac control with `filling.json`, the chest field and valve meshes, pinned in [cardiac.json](../app/src/cardiac.json). |
| `media/` | The adopted v0.2 reference media, stored by digest. Use only licensed copies. The clinical references have separate terms from the code. |

An existing prepared review directory works as `--inputs`. A minimal copy
needs only the two viewer modules and the catalog’s `sources` object for
the 83 clinical sources used by 89 views. The [reference pin](../app/src/guided-studies.json)
covers those records including attribution. Startup checks each selected
image. The standalone session has no report, export, evidence selection
or candidate save route.

If starting from the [sealed cardiac study and filling control](../../../experiments/ultrasound-sweep/volumetric/README.md#rebuild-the-articulated-fetal-heart),
set `SEALED` to the original cardiac volume root. Generate the absent
`study/` once with the following command. This requires the original
sealed inputs. Rebuild older v2 installations into a new directory. The combined Workbench study has a different digest.

```sh
uv run --offline --no-sync python -m sites.workbench.regional_study "$SEALED" "$GUIDE_DATA/study"
```

The adopted media directory can omit the liver frame. Supply the verified
copy under `media/84c16e6b7c4a8028b7776324be1e8d0ce184dfc5467eac92d233fa7256403eea`
or hydrate its tracked source using
`git lfs pull --include="experiments/ultrasound-sweep/research/acquired/liver-48.webp"`.
A Git LFS pointer alone cannot render the image.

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
two tracks from the [authoring registry](../app/src/probe-paths.json).

The offline gate runs the [source-only catalog checks](../tests/guides.test.mjs)
and compiles this player without private data. For playback verification
with Chrome and Playwright configured as for the Workbench tests, run
`node sites/workbench/tests/guides.mjs http://127.0.0.1:8866/`. The test
interrupts one load in its own browser, checks recovery, free manipulation,
phase changes, return to the guide and reference availability, then
compares both complete ordered B-mode sequences with Workbench.
