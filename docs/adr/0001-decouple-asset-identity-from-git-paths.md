# Decouple asset identity and governance from Git paths

**Package boundary approved · 2026-12-02.** A package owns members within the directory a maintainer moves. Nested packages have disjoint ownership. Its v2 declaration always uses a nonempty `assets` array, including for a single lineage. An export is the unit another owner references.

Keep declarations with packages and derive the AssetKit registry from them. A separate path catalog would require a second edit for every package move.

Use the existing asset, revision and export IDs for cross-package lookup. Pin exact bytes when a build, review or playback depends on them. Provenance, review, admission and release decisions remain with their respective owners. The registry can resolve a declaration independently of those decisions. A release carries its own sealed route and byte identities.

The [thyroid pilot](https://github.com/qianyizhang/med-assets/blob/5ebb90fdba692284f3dfde589eacae10d84030eb/docs/architecture/location-independent-packages-spec.md) used a moved package to reproduce sealed Worked playback. The [current resolution test](../../src/assetkit/tests/test_location_independent_packages.py) checks thyroid identity without Gallery or payloads. The [package move guide](../../src/assetkit/DESIGN.md#moving-a-package) links the executable checks and the v2 cutover record. Re-homing the atlases retains the separate [AG-ATL-001 decision](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-ATL-001-rehome-imported-atlases.md).
