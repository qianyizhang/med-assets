# Medical teaching assets

Browse [Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/) for teaching material or try [Ultrasound Anatomy](https://qianyizhang.github.io/med-assets/) for probe practice. This beta collection includes editable models, registered assemblies, diagrams and runnable lessons. Check each package’s license and teaching limits before reuse.

| I want to… | Start here |
| --- | --- |
| Find a model or its evidence | [AssetKit](src/assetkit/README.md) · [Maintained teaching files](docs/gallery/maintained-models.md) · [Source studies](sources/) |
| Rebuild, review or retire an asset | [Workflow](docs/WORKFLOW.md#maintaining-an-asset) · [Teaching rubric](docs/guides/asset-quality.md) · [Collection maintenance](docs/WORKFLOW.md#collection-maintenance) · [Retention](docs/WORKFLOW.md#retention) |
| Contribute | [Instructions](AGENTS.md) · [Glossary](GLOSSARY.md) · [Decisions](docs/DECISIONS.md) · [Open work](records/work-items/backlog.md) |
| Replay an experiment | [Dental films](experiments/dental-image26/) · [Collection archives](transport/README.md#restore-an-archived-collection) |

## Anatomy Gallery

Use **Asset Library** to choose a revision and **Use Cases** to open a lesson. Find **Compare** and **3D Stage** under Tools. See the [routes and API](docs/gallery/routes-and-api.md), [product requirements](docs/gallery/README.md), [design guide](docs/gallery/design.md) and [local build](sites/anatomy-gallery/README.md#restore-and-build-locally).

## Ultrasound Anatomy

**[Try Ultrasound Anatomy](https://qianyizhang.github.io/med-assets/)** · [中文版](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open in Anatomy Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery)

Why does the same blood vessel look like a circle in one scan and a long channel in another? Open the [right carotid guide](https://qianyizhang.github.io/med-assets/#carotid/0/0), compare its first two views and watch where the scan plane crosses the vessel. Select **Anatomy** to check the tissues in that slice, then **Match angle** to try to reproduce the view yourself.

The [renderer](packages/ultrasound-runtime/volumetric/shaders.js) samples the same plane for the grayscale scan and tissue map. The [fetal heart](models/pregnancy_mid_ultrasound/cardiac-parts.md) shows how the model places vessels and valves in a shared frame. See [teaching scope and known limitations](docs/ultrasound/README.md) before using the simulator. It has no clinical validation for diagnosis or measurement.

[v1.0.1 selection and remaining limits](docs/ultrasound/release-v1.0.1.md) · [Pages builds and recovery](sites/workbench/delivery/README.md#github-pages-from-main) · Pull requests build the public site for review. A push to `main` publishes the verified build through GitHub Actions.

### Ultrasound entry points

- [Echo Atlas](https://qianyizhang.github.io/med-assets/echo-atlas/) retains the original frame-based demonstration.
- [Workbench Guides and Scanner](sites/workbench/README.md) share a private installation for authoring and review.
- [Frozen Development](sites/workbench/README.md#development) replays older tours locally. [Asset Library](sites/anatomy-gallery/README.md#ultrasound-anatomy) retains their models.

## Local checkout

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
