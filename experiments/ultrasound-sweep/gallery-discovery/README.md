# Standalone sweep playback for the Gallery

The Gallery candidate replays the verified Wave 3A standalone acquisitions from this package. A named view opens its original pose, modeled B-mode, overlay and registered 3D scene. Each export in Asset Library links to the named views of the sweeps that load its exact bytes. The [worked-exam package](../gallery-worked/README.md) has its own timelines and reuses these exact payloads.

[Catalog](catalog.json) records the assembled tour IDs, keyframes, source-specific reference dispositions, mesh identities and study-only tour IDs at `747d6e12`. The [receipt](receipt.json) pins the catalog, track and reference declarations and per-sweep archives. The 28 playback ZIPs retain about 127 MiB for the offline Gallery. They contain generated poses, modeled image sequences and unique scene context. The gallbladder pack also supplies the common curved probe and its dimensions. The separate longitudinal gallbladder still is an acquired CC BY 4.0 comparison. Other admitted acquired plates and native mesh exports come directly from their verified repository owners during assembly. Noncommercial images remain source-only. The compiled package includes the credits, adaptation notes and reuse terms. The imported Workshop notice refers to its original Apache license path. The Gallery includes the full [retained label-source license](../../../body/anatomy-workshop-r1/docs/licenses/TotalSegmentator-v2.0.1-LICENSE.txt) alongside the [dataset terms](../../../body/anatomy-workshop-r1/docs/licenses/CC-BY-4.0.txt).

## Restore the playback packs

From the repository root, restore the five pinned [R2 Object Library collections](../../../transport/collection-archives.json).

```sh
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-01
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-02
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-03
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-04
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-05
```

Run the ordinary [Gallery candidate build](../../../sites/anatomy-gallery/README.md#restore-and-build-locally) with the restored packs and hydrated tracked media. The build verifies the ZIPs against the tracked receipt. The candidate seals the player, pinned Three.js runtime and assembled playback files into verified release packs. Serve the Gallery with its packed preview. To use a static HTTP server, [export a portable player](../../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) from the selected release.

## Refresh the playback packs

To refresh the retained inputs after an approved acquisition change, first run the [study assembly and verification](../README.md#replay). Pass that verified delivery and a fresh output directory to the freezer. Compare its receipt and route dispositions before replacing the package.

```sh
uv run python sites/anatomy-gallery/tools/ultrasound_discovery.py "$ASSEMBLED_STUDY" "$FRESH_OUTPUT"
```

Use the [Gallery admission plan](../../../sites/anatomy-gallery/README.md#candidate-library-admission) to update the exact Library readers. The candidate build checks those readers against AssetKit. Run the `ultrasound` and `library` Gallery browser cases against the built preview with the study server stopped. The [work item](../../../records/work-items/items/AG-GAL-032-ultrasound-asset-discovery.md) owns the grouping decision and verification scope.
