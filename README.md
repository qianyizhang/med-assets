# Medical teaching assets

Use this beta collection of models, assemblies and diagrams to build anatomy lessons. Start with [Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/) or [practice a scan](https://qianyizhang.github.io/med-assets/). A teaching review covers a specific task on a specific export. Check the [terms and attribution](sources/README.md) and [teaching limits](reviews/README.md) before reuse.

| I want to… | Start here |
| --- | --- |
| Find a model or see who uses it | [AssetKit](#assetkit) · [Local library](sites/assetkit/README.md) · [Teaching register](docs/gallery/maintained-models.md) |
| Explore a body system or teach a lesson | [Anatomy Gallery](#anatomy-gallery) · [Body Systems](lessons/body-systems/README.md) · [Lesson authoring](docs/gallery/use-cases/README.md#develop-a-use-case) |
| Practice a scan or review a guide | [Ultrasound Anatomy](#ultrasound-anatomy) · [Private Workbench](sites/workbench/README.md) · [Review a change](docs/ultrasound/README.md#make-a-change) |
| Prepare geometry for Bio OS | [Selection and handoff](lessons/bio-os/README.md) · [Biological asset standard](docs/guides/biological-assets.md) |
| Rebuild, review or retire an asset | [Workflow](docs/WORKFLOW.md#maintaining-an-asset) · [Teaching rubric](docs/guides/asset-quality.md) · [Retention](docs/WORKFLOW.md#retention) · [Recovery](transport/README.md#restore-an-archived-collection) |

## AssetKit

From a [local checkout](#local-checkout), run `uv run assetkit serve` to browse the [local library](sites/assetkit/README.md). For a command-line example, trace a liver export to its readers with `uv run assetkit impact anatomy:s1233:liver-window@r02:liver`. The [quickstart](src/assetkit/README.md#quickstart) shows how to find an export and check its pins.

A package default, a Gallery recommendation and the revision a lesson uses can all differ. Follow the [exact teaching selection](docs/guides/teaching-assessments.md) when changing a learner view.

## Anatomy Gallery

Choose a revision in **Asset Library** or a lesson in **Use Cases**. Try [Body Systems](https://med-assets-model-survey.landy123007.chatgpt.site/#/use-cases/systems) to see how structures fit together. Under Tools, **Compare** opens authored reviews and **3D Stage** lets you inspect a scene.

[Routes and API](docs/gallery/routes-and-api.md) · [Product requirements](docs/gallery/README.md) · [Design guide](docs/gallery/design.md) · [Local build](sites/anatomy-gallery/README.md#restore-and-build-locally)

## Ultrasound Anatomy

**[Try Ultrasound Anatomy](https://qianyizhang.github.io/med-assets/)** · [中文版](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open in Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery)

Why does the same blood vessel look like a circle in one scan and a long channel in another? Open the [right carotid guide](https://qianyizhang.github.io/med-assets/#carotid/0/0), compare its first two views and watch where the scan plane crosses the vessel. Select **Anatomy** to check the tissues in that slice, then **Match angle** to try to reproduce the view yourself.

The [renderer](packages/ultrasound-runtime/volumetric/shaders.js) samples the same plane for the grayscale scan and tissue map. The [fetal heart](models/pregnancy_mid_ultrasound/cardiac-parts.md) shows how the model places vessels and valves in a shared frame. See [teaching scope and known limitations](docs/ultrasound/README.md) before using the simulator. It has no clinical validation for diagnosis or measurement.

[v1.0.1 selection and remaining limits](docs/ultrasound/release-v1.0.1.md) · [Pages builds and recovery](sites/workbench/delivery/README.md#github-pages-from-main) · [Gallery packaging](sites/anatomy-gallery/README.md#include-ultrasound-guides)

### Ultrasound entry points

- [Workbench Guides and Scanner](sites/workbench/README.md) share a private installation for authoring and review.
- [Historical playback](sites/workbench/README.md#historical-playback) requires the archived launcher and original private inputs. [Asset Library](sites/anatomy-gallery/README.md#ultrasound-anatomy) still lists selected meshes and evidence.

## Local checkout

Start with the [ownership map](docs/WORKFLOW.md#ownership) to locate the package, its consumers and the checks for a change. See [contributing](CONTRIBUTING.md), [terms](GLOSSARY.md), [decisions](docs/DECISIONS.md) and [open work](records/work-items/backlog.md).

Use Git LFS, `uv` (defaulting to Python 3.12 via `.python-version`), the [pinned Node.js version](.nvmrc) with npm and a C11 compiler available as `cc`. With nvm, run `nvm use` after `cd med-assets`. These [checks](docs/WORKFLOW.md#verification) work with LFS pointers.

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
- **Backup coverage** · [Exact-tree planning and local byte checks](transport/README.md#offline-backup-verification).
- **Original import** · [Source identities and current exceptions](docs/WORKFLOW.md#import-and-source-integrity).
