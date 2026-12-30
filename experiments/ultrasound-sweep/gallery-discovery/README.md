# Standalone sweep playback for the Gallery

**Historical credit correction.** The frozen catalog records CC BY 4.0 for the three Bryczkowski aortic screening figures. The [article license](https://pmc-oa-opendata.s3.amazonaws.com/PMC9930368.1/PMC9930368.1.xml) is [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Use the [corrected source records](../research/aortic-screening.json) for new comparisons. The original catalog stays pinned for playback.

Use [frozen local Development](../../../sites/workbench/README.md#development) to reopen these acquisitions. Gallery resolves [Library assets](../../../reviews/ultrasound/README.md) independently. Assembly belongs to the earlier checkout at `5af68c19`.

[Catalog](catalog.json) records the assembled tour IDs, keyframes, source-specific reference dispositions, mesh identities and study-only tour IDs. The [receipt](receipt.json) pins the catalog, track and reference declarations and per-sweep archives. The 28 playback ZIPs retain about 127 MiB for the offline Gallery. They contain generated poses, modeled image sequences and unique scene context. The gallbladder pack also supplies the common curved probe and its dimensions. The separate longitudinal gallbladder still is an acquired CC BY 4.0 comparison. Other admitted acquired plates and native mesh exports come directly from their verified repository owners during assembly. Noncommercial images remain source-only. The compiled package includes the credits, adaptation notes and reuse terms. The imported Workshop notice refers to its original Apache license path. The Gallery includes the full [retained label-source license](../../../body/anatomy-workshop-r1/docs/licenses/TotalSegmentator-v2.0.1-LICENSE.txt) alongside the [dataset terms](../../../body/anatomy-workshop-r1/docs/licenses/CC-BY-4.0.txt).

When the last standalone slot for a registered native mesh moves, an exact Worked binding still reads its digest route from the verified package export. Discovery retains its independent geometry pack ownership and verifies the mesh at freeze and assembly. An existing Library revision remains discoverable while the exact Worked alias still reads it. Archive-backed retention remains in the catalog.

## Restore the playback packs

From the repository root, restore the five pinned [R2 Object Library collections](../../../transport/collection-archives.json).

```sh
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-01
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-02
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-03
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-04
uv run python transport/tools/restore_collection.py ultrasound-gallery-discovery-05
```

Run the historical Gallery builder from `5af68c19` with the restored packs and hydrated tracked media. The build verifies the ZIPs against the tracked receipt. The candidate seals the player, pinned Three.js runtime and assembled playback files into verified release packs. Serve the Gallery with its packed preview. To use a static HTTP server, use the [historical portable export command](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) in its original checkout.

## Refresh the playback packs

Historical only. Use the [recorded procedure](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/gallery-discovery/README.md) from the matching checkout. The retained catalogs and receipts describe previously issued inputs. New Gallery builds never assemble these packs.
