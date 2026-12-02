# Decouple asset identity and governance from Git paths

**Package boundary approved · 2026-12-02.** A package owns members within the directory a maintainer moves. Nested packages have disjoint ownership. Its v2 declaration always uses a nonempty `assets` array, including for a single lineage. An export is the unit another owner references.

**Proposed implementation.** Keep declarations with packages and derive the AssetKit registry from them. A separate path catalog would require a second edit for every package move.

Use the existing asset, revision and export IDs for cross-package lookup. Pin exact bytes when a build, review or playback depends on them. Provenance, review, admission and release decisions remain with their respective owners. The registry can resolve a declaration independently of those decisions. A release carries its own sealed route and byte identities.

The [design and acceptance criteria](../architecture/location-independent-packages-spec.md) cover mixed record versions, shared package roots, historical and unavailable members, release parity and exact recovery. The first proposed proof is a thyroid lesson replay with the package moved. Re-homing the atlases retains the separate [AG-ATL-001 decision](../../records/work-items/items/AG-ATL-001-rehome-imported-atlases.md).
