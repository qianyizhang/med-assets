# Offline worked-exam playback

Use **Use Cases → Ultrasound Anatomy → Worked exams** in the local Gallery candidate. The 32 visits include 410 named chapters, their modeled acquisitions, available 3D companions, worked case pages and reports. The packed Gallery serves the worked routes under `/ultrasound-player/worked/` through both the Worker and the local preview. [Restore the release or export the portable player](../../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) to use the same visits without replaying the study assembly. Noncommercial comparisons appear as source and rights citations. The external standalone cardiac reference player and its panel images have separate delivery scope.

[Catalog](catalog.json) lists the visits, groups same-byte routes by SHA-256, and pins the chapter-specific identities used to check Library review currency. A chapter may have both a registered CT sweep and an authored pathology companion. [Receipt](receipt.json) pins the assembly inputs, catalog and playback archives. The shipped `exams.zip` holds the worked presentation and its unique context. `aaa-acquisitions.zip` holds the registered AAA acquisitions. Together they add about 28 MB of compressed data. Files already in the standalone player or governed model packages reuse their exact bytes during assembly.

## Restore the playback packs

From the repository root, restore the pinned [R2 Object Library collection](../../../transport/collection-archives.json).

```sh
uv run python transport/tools/restore_collection.py ultrasound-gallery-worked
```

The ordinary [Gallery build](../../../sites/anatomy-gallery/README.md#restore-and-build-locally) checks the restored archives, every archive entry, reused media identity and declared route before sealing the packed Worker manifest. [Wave 4B verification](../../../records/campaigns/ultrasound-refinement/wave-4b/README.md) covers archive replay, rights, the actual visits and local failure paths.

## Refresh the playback packs

Build the study with `--gallery-worked` and the existing [study replay inputs](../README.md#replay), including the registered AAA acquisition bundle. Pass the resulting compact study and a verified Gallery standalone player tree to the package freezer with a fresh destination. Compare the new receipt and route inventory before updating the retained files.

```sh
uv run python sites/anatomy-gallery/tools/ultrasound_worked.py "$ASSEMBLED_WORKED" "$STANDALONE_PLAYER" "$FRESH_OUTPUT"
```
