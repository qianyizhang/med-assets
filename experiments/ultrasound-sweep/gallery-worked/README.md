# Offline worked-exam playback

Use **Use Cases → Ultrasound Anatomy → Worked exams** in the local Gallery candidate. The 32 visits include 410 named chapters, their modeled acquisitions, available 3D companions, worked case pages and reports. The packed Gallery serves the worked routes under `/ultrasound-player/worked/` through both the Worker and the local preview. [Restore the release or export the portable player](../../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) to use the same visits without replaying the study assembly. Noncommercial comparisons appear as source and rights citations. The external standalone cardiac reference player and its panel images have separate delivery scope.

[Catalog](catalog.json) lists the visits, groups same-byte routes by SHA-256, and pins the chapter-specific Library review identities. Its registered acquisitions record saved frames, approved chapter-scoped exceptions and original-playback holds. A chapter can pair its primary acquisition with a separate anatomy companion. The [receipt](receipt.json) pins the assembly inputs, catalog and playback archives. `exams.zip` holds the worked presentation and unique acquisition inputs. `aaa-acquisitions.zip` holds the registered AAA acquisitions. Files already in the standalone player or governed model packages reuse their exact bytes.

## Restore the playback packs

For the canonical Wave 5B local seal, use the `worked-final` package in the [closeout bundle](../../../records/campaigns/ultrasound-refinement/wave-5b/README.md). Match its receipt and catalog against the tracked files and verify both archive identities against the receipt before copying the ZIPs into this directory. The Gallery build verifies each ZIP and its entries again.

The earlier Wave 5A context uses the pinned archival collection through its pre-closeout source revision. From that checkout, restore the [Object Library collection](../../../transport/collection-archives.json).

```sh
uv run python transport/tools/restore_collection.py ultrasound-gallery-worked
```

The ordinary [Gallery build](../../../sites/anatomy-gallery/README.md#restore-and-build-locally) checks the restored archives, every archive entry, reused media identity and declared route before sealing the packed Worker manifest. [Wave 4B verification](../../../records/campaigns/ultrasound-refinement/wave-4b/README.md) covers archive replay, rights, the actual visits and local failure paths.

## Rebuild the canonical local packs

Use the retained Batch 3 candidate including its verification directory, the pinned Wave 5A packed release, and the retained Wave 5A Worked receipt and catalog. The [canonical freezer](../worked_slicer/canonical.py) verifies those inputs, applies the exact [approved scopes and drawer retirements](../../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json), and writes a fresh package. Compare the result to the tracked catalog and receipt before installing its ZIPs.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
uv run python -m worked_slicer.canonical "$ACCEPTED_OVERLAY" "$WAVE_5A_RELEASE" \
  "$WAVE_5A_WORKED_PACKAGE" "$FRESH_OUTPUT"
```

## Rebuild the historical source packs

In the historical checkout, build the study with `--gallery-worked` and the existing [study replay inputs](../README.md#replay), including the registered AAA acquisition bundle. Pass the resulting compact study and a verified Gallery standalone player tree to the package freezer with a fresh destination. Compare the receipt and route inventory against that checkout.

```sh
uv run python sites/anatomy-gallery/tools/ultrasound_worked.py "$ASSEMBLED_WORKED" "$STANDALONE_PLAYER" "$FRESH_OUTPUT"
```
