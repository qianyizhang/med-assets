# Medical teaching assets

This repository is in beta. We ship in small, verified iterations and retire superseded assets and manifest entries as their readers migrate. See the [beta retention policy](docs/WORKFLOW.md#retention).

- **Contents** · Editable 3D models, registered assemblies, 2D diagrams and runnable lessons.
- **Use** · Education. See each package's source, license, review scope and limitations.
- **Find** · [AssetKit for reusable 3D assets](src/assetkit/README.md), [asset and evidence owners](docs/WORKFLOW.md#ownership), [source studies](sources/).
- **Experiment** · [Dental films and offline replay](experiments/dental-image26/).
- **Contribute** · [Repository instructions](AGENTS.md), [glossary](GLOSSARY.md), [teaching-asset rubric](docs/guides/asset-quality.md), [asset admission](docs/WORKFLOW.md#asset-admission), [verification](docs/WORKFLOW.md#verification), [decisions](docs/DECISIONS.md).
- **Maintain collections and assets** · [Teaching collection maintenance](docs/guides/collection-maintenance.md) and [asset rebuild, promotion, release and retirement](docs/WORKFLOW.md#maintaining-an-asset).
- **Follow work** · [Work-item backlog](records/work-items/backlog.md) and [asset toolkit campaign results](records/campaigns/asset-toolkit.md).

The [maintained 3D family list](docs/gallery/maintained-models.md) identifies each maintained family and its selected teaching files. The [collection archives](transport/README.md#restore-an-archived-collection) restore cold replay inputs and historical evidence.

## Anatomy Gallery

Open the [live Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/) to browse Asset Library or explore a teaching collection under Use Cases. Compare and 3D Stage are available under Tools. For the Gallery’s organization and authoring contracts, see the [product requirements](docs/gallery/README.md) and [design guide](docs/gallery/design.md). For local builds and replay, see the [Gallery source](sites/anatomy-gallery/) and [Body Systems lesson](lessons/body-systems/).

## Ultrasound Anatomy

**[Try Ultrasound Anatomy v1.0](https://qianyizhang.github.io/med-assets/)** · [中文版](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open in Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery)

Why does the same blood vessel look like a circle in one scan and a long channel in another? Open the [right carotid guide](https://qianyizhang.github.io/med-assets/#carotid/0/0), compare its first two views and watch where the scan plane crosses the vessel. Select **Anatomy** to check the tissues in that slice, then **Match angle** to try to reproduce the view yourself.

**How the scan is made**

1. **Build the anatomy.** Generate and refine 3D tissue models for the structures each guide needs. For example, the [fetal heart model](models/pregnancy_mid_ultrasound/cardiac-parts.md) places the vessels and valves in the same coordinate system as the surrounding anatomy. Inspect neighboring slices to check which landmarks remain visible as the probe moves.
2. **Simulate the image.** The [renderer](packages/ultrasound-runtime/volumetric/shaders.js) samples the tissue volume at the virtual probe’s position and angle. It models echoes, speckle and acoustic shadows. The grayscale scan and the colored tissue map come from the same plane.
3. **Practice the movement.** Each of the [44 guides](sites/workbench/guides/README.md) connects a landmark to a probe position. Across nine regions and 123 stops, learners can follow a sweep, explore nearby planes and return to a target view.

[Teaching scope and known limitations](docs/ultrasound/README.md) · The simulator supports anatomy and probe practice. It has no clinical validation for diagnosis or measurement.

[Pages builds and recovery](sites/workbench/delivery/README.md#github-pages-from-main) · Pull requests preview the public build. Merging to `main` publishes it through GitHub Actions.

### Ultrasound entry points

- [Echo Atlas](https://qianyizhang.github.io/med-assets/echo-atlas/) retains the original frame-based demonstration.
- [Workbench Guides and Scanner](sites/workbench/README.md) share a private installation for authoring and review.
- [Gallery](sites/anatomy-gallery/README.md#ultrasound-anatomy) retains ultrasound models in Asset Library. The older player is available through [frozen local Development](sites/workbench/README.md#development).

## Local checkout

Use Git LFS, `uv` (defaulting to Python 3.12 via `.python-version`), the [pinned Node.js version](.nvmrc) with npm and a C11 compiler available as `cc`. With nvm, run `nvm use` in the checkout before installing dependencies or running checks. The first check runs on LFS pointers.

```sh
git lfs install
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/qianyizhang/med-assets.git
cd med-assets
npm ci --ignore-scripts
uv sync --locked
uv sync --script experiments/ultrasound-sweep/volumetric/test_raster.py
uv run pre-commit install
uv run python tools/verify.py offline
uv run pytest src/assetkit/tests
```

- **Payloads** · [Public downloads and Git/LFS recovery](transport/README.md).
- **Blender** · [Restore original editable scenes](transport/README.md#editable-blender-sources) before source replay. [Choose live iteration or headless replay and set up Blender MCP](docs/WORKFLOW.md#blender-workflow).
- **Backup coverage** · [Exact-tree planning and local byte checks](docs/BACKUP_CHECK.md).
- **Original import** · [Source identities and current exceptions](docs/WORKFLOW.md#import-and-source-integrity).

## Public teaching site

[Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/) is the canonical teaching site. Use the [build and recovery guide](sites/anatomy-gallery/) for local use and the [route and API guide](docs/gallery/routes-and-api.md) for current entry points.
