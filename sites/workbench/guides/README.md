# Guided ultrasound player

Explore the mid-trimester pregnancy, adult abdomen and adult heart in one
read-only local player. The [glossary](../../../GLOSSARY.md#ultrasound-acquisition)
defines scan region, guided action, guide step, Protocol View and sweep.

## Try a guide

Choose the region and guide in the left sidebar. Each region remembers its
last stop until reload. A link such as [adult heart](http://127.0.0.1:8866/#heart/0/0)
opens a guide at the indicated position. A reload restores the stop and
its original settings.

- **Watch** plays the registered fetal chest and pelvis sweeps. Other guides
  advance between independent acquisitions. The timeline names the stops.
- **Practice** starts with one angular offset. Drag with the indicated
  tool to reproduce the target. The hint compares probe poses in the
  simulation. It provides no image-quality or clinical assessment.
- **Explore** lets you drag the probe across the visible sampled skin.
  Right-drag to orbit, shift-drag to pan and scroll to zoom. Switch tools to
  tilt, rock or rotate. Click a part to isolate it. Resume guide restores
  the selected stop. The clinical reference stays with the stop.
- **Anatomy** shows the tissue slice. Color denotes model labels. Blood
  space can represent multiple vessels or chambers. In the fetal heart,
  compare ejection and filling. In the adult heart, the phase menu switches
  between saved anatomical configurations at the same probe pose.

This prototype uses synthetic fields. Independent source images can differ
in subject, phase, cropping and orientation. Click a reference to compare
and read the credits. The controls do not simulate continuous cardiac
motion, blood flow or measurements.

## Build and serve

Use the [Workbench setup](../README.md#open-a-prepared-workbench-on-macos),
Node 24 and the repository Python environment. Prepare the registered
[cardiac study and filling control](../../../experiments/ultrasound-sweep/volumetric/README.md#rebuild-the-articulated-fetal-heart)
and the adopted v0.2 reference media. Keep them local. Set `STUDY` to the
directory containing the sealed study and its matching filling control.
Set `LESSONS` to the prepared review input root containing the lesson
catalog and viewer. From the repository root run

```sh
BUILD=$(mktemp -d "$PWD/.artifacts/guides.XXXXXXXX")
node_modules/.bin/vite build sites/workbench/guides --config sites/workbench/app/vite.config.js --outDir "$BUILD"
uv run python -m sites.workbench.guides --build "$BUILD" --inputs "$LESSONS" \
  --study "$STUDY/sealed" --filling "$STUDY/filling" \
  --media .artifacts/ultrasound-workbench/0.2.0-candidate.1/media --port 8866
```

Open [the local player](http://127.0.0.1:8866/). Stop the foreground server
with Control–C. The player loads only the selected region and variant.
The server verifies the study digest, renderer, companion field, valve
meshes and reference bytes. The guide catalog lives in [guides.js](guides.js).
The two continuous paths stay in [the Workbench registry](../app/src/probe-paths.json).

With Chrome and Playwright configured as for the Workbench tests, run
`node sites/workbench/tests/guides.mjs http://127.0.0.1:8866/`. The test
interrupts one load in its own browser, checks recovery, free manipulation,
phase changes, return to the guide and reference availability, then
compares both complete ordered B-mode sequences with Workbench.
