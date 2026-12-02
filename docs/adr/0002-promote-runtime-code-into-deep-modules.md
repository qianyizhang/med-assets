# Promote shared runtime code into maintained modules

**Python verification implemented.** Gallery assembly and Workbench release preflight share the [Worked file verifier](../../src/med_assets/ultrasound/catalog.py) and [standalone player checks](../../src/med_assets/ultrasound/player.py). These verify file paths and byte pins, parse player declarations and check standalone directory aliases against their index claims. Gallery assembles the player, and Workbench verifies its inputs and builds its inventory.

The remaining proposal gives the ultrasound engine a maintained Python home in the existing `med_assets.ultrasound` namespace and the shared browser player a home in `packages/ultrasound-runtime/`. Keep authored visits with the lesson and host-specific composition with each site. This gives a physics change, a new teaching visit and a Workbench change distinct owners.

Develop this independently of package relocation. Verify installed imports and delivered playback before retiring each old entry point. Keep historical receipts pinned to their producer revisions. Reseal the current Worked receipt following the established [compaction precedent](../../records/campaigns/repository-compaction.md). Preserve the Body Systems teaching-media restore when folding its maintained exporter into the lesson and shared library.

Promote repeated recipe code when maintained callers can share an interface and their outputs verify. Co-located asset-specific recipes and historical replay retain their owners. The [architecture spec](../architecture/location-independent-packages-spec.md) defines the proposed interfaces and acceptance checks.
