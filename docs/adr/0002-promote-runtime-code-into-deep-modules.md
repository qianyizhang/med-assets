# Promote shared runtime code into maintained modules

In the [frozen player checkout](https://github.com/qianyizhang/med-assets/tree/5af68c199e870b62150b834400df795bb250399d), Gallery assembly and Workbench release preflight shared the [Worked file verifier](https://github.com/qianyizhang/med-assets/blob/5af68c19/src/med_assets/ultrasound/catalog.py) and [standalone player checks](https://github.com/qianyizhang/med-assets/blob/5af68c19/src/med_assets/ultrasound/player.py). That assembly workflow is retired. [Workbench Development](../../sites/workbench/README.md#development) requires a historical checkout for playback. Keep historical Worked receipts and acquisition inputs with their producer revisions.

The [ultrasound runtime package](../../packages/ultrasound-runtime/) now shares regional study loading and rendering between Guides and Scanner. The [Ultrasound Anatomy lesson](../../lessons/ultrasound-anatomy/README.md#worked-visits) retains the authored visits. [AssetKit](../../src/assetkit/ultrasound/) checks case records and [ultrasound exports in the Asset Library](../../reviews/ultrasound/README.md). Keep the four [geometry-stage witnesses](../../packages/ultrasound-runtime/README.md#frozen-geometry-stage-witnesses) at their original paths for the pinned acquisition recipes.

The runtime move is independent of asset-package relocation. Verify installed imports and delivered playback when changing these boundaries. For historical receipt changes, see the [compaction precedent](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/repository-compaction.md).

The [Body Systems lesson](../../lessons/body-systems/README.md) owns the maintained render and export workflow and the teaching-media checksum list. Fresh export verifies the scene bindings and reconstructs the approved WebPs. Original receipts retain their historical identities, and the dated viewer remains in Git.

Promote repeated recipe code when maintained callers can share an interface and their outputs verify. Co-located asset-specific recipes and historical replay retain their owners. See [AssetKit](../../src/assetkit/DESIGN.md#moving-a-package) for package moves and acceptance checks.

The [local closeout](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/records/campaigns/runtime-consolidation-handoff.md) records the five reviewed commits, release identities, recovery checks and frozen-source exceptions.
