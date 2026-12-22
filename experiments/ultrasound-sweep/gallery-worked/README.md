# Offline worked-exam playback

Use **Use Cases → Ultrasound Anatomy → Worked exams** in the local Gallery candidate. The 32 visits include 388 registered chapters and 22 chapters on ordinary playback. The packed Gallery serves the worked routes under `/ultrasound-player/worked/` through both the Worker and the local preview. The Worked index links the 18 standalone duplex stations and 17 standalone cardiac views. [Restore the release or export the portable player](../../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player) to use the same visits without replaying the study assembly. Noncommercial comparisons appear as source and rights citations.

[Catalog](catalog.json) lists the visits and pins the chapter-specific Library review identities. Its registered acquisitions record saved frames, approved chapter-scoped exceptions and original-playback holds. A chapter can pair its primary acquisition with a separate anatomy companion. The catalog pins the compact `catalog-objects-*.json` and `catalog-standalone-routes-*.json` files, which declare the media backings and standalone route claims. The [receipt](receipt.json) pins the assembly inputs, catalog and playback archives. `exams.zip` holds the Worked presentation and unique acquisition inputs. `aaa-acquisitions.zip` holds the registered AAA acquisitions. `standalone-additions.zip` holds the duplex and cardiac namespaces and their supporting resources. The Gallery reader restores those files before resolving the Worked aliases that reuse them.

## AssetKit lifecycle migration

The registry migration refreshed seven input hashes in `receipt.json` for three cardiac records and four reader or reseal scripts. The catalog and playback pack identities are unchanged. For a byte comparison of the original Wave 2 receipt, use the pre-migration package at `e7b96bf6`.

## Restore the playback packs

The Wave 2 HRA seal uses the exact Batch 1 Gallery and Worked predecessors.
From the Slice 2A checkout, hydrate the declared exports and supply the
predecessor release and its portable `ultrasound-player` directory. Extract the
Batch 1 Worked receipt, catalog and shards from `1883ad43` or use a verified
copy of that package. The resealer checks the predecessor pins and each player
file, then rebinds the selected geometry while checking the saved chapter and
acquisition data. Compare the resulting receipt, catalog and all three ZIPs
against this checkout before installing the ZIPs.

```sh
export PYTHONPATH=src:experiments/ultrasound-sweep:sites/anatomy-gallery/tools
uv run python -m worked_slicer.reseal_wave2 "$BATCH_1_RELEASE" \
  18abc90c02031198e696f02c9d6c66c5f3c24369b67c4304a7880bf1cb98cc9e \
  "$BATCH_1_PLAYER" "$BATCH_1_WORKED" \
  e3ecd9f90a55abc8a3af8f9511ff26402b31fd9910e152a9699b4bd5d5db9ce1 \
  "$FRESH_WORKED_OUTPUT" \
  --predecessor-source 1883ad43 \
  --discovery-track breast-track.json \
  --edit breast-supplemental-screening/survey-lobes \
  --edit breast-supplemental-screening/right-survey-fat \
  --edit breast-supplemental-screening/left-survey-fat \
  --edit breast-limited/focused-lobes \
  --edit breast-limited/left-focused-fat \
  --edit breast-retroareolar-cyst/breast-fat
```

The Wave 2 pregnancy seal uses the verified Slice 2A Gallery and Worked
package that remained active at `90e3c581`. From the Slice 2C checkout,
hydrate the donor exports and verify the predecessor release, portable
player and complete Worked package. The resealer reads the outgoing meshes
from that player, checks the authored placements against their indexed
surfaces in RAS millimetres and checks the unchanged acquisition inputs.
Compare the resulting receipt, catalog shards and all three ZIPs to the
accepted package before installing the ZIPs.

```sh
export PYTHONPATH=src:experiments/ultrasound-sweep:sites/anatomy-gallery/tools
uv run python -m worked_slicer.reseal_wave2 "$CT_CLOSEOUT_RELEASE" \
  aa5b5b36c2d731cc5947d6fd9a6707a3db2d726d3ff5bfc1490cacb5f9f253b8 \
  "$CT_CLOSEOUT_PLAYER" "$CT_CLOSEOUT_WORKED" \
  8c60f8c6e3be584476e7ef5b3874f13e9376fc0eb4248b0eef96cab759d302f1 \
  "$FRESH_WORKED_OUTPUT" --predecessor-source 90e3c581 \
  --edit pregnancy-early-normal/right-ovary --edit pregnancy-early-normal/right-follicles \
  --edit pregnancy-early-limited/right-ovary --edit pregnancy-early-limited/right-follicles \
  --edit pregnancy-early-abnormal/right-ovary --edit pregnancy-early-abnormal/right-follicles \
  --edit pregnancy-first-abnormal/heart-interface --edit pregnancy-first-abnormal/stomach \
  --edit pregnancy-first-limited/cardiac-region --edit pregnancy-first-limited/stomach
```

RGC-007 issued three successive seals. Replay each at the listed source commit with hydrated Discovery packs, the exact predecessor release, and a fresh output directory. Compare the three archive identities, catalog shards and receipt against the package at that commit.

| Source commit | Seal | Predecessor Gallery manifest SHA-256 |
| --- | --- | --- |
| `ea73309e` | HRA breast and axilla | `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09` |
| `142bf30a` | s1233 abdomen | `10387b04165d97e777ece7b78b6c00eead1cc3d376f2c83f4af5b109a39ec850` |
| `21fe4134` | s1127 neck | `eb83489f8cb909b77a055f58cd7c7309cb624d04ae6bcc831be1398d574ba781` |

Run the corresponding command from the repository root.

```sh
export PYTHONPATH=src:experiments/ultrasound-sweep:sites/anatomy-gallery/tools
uv run python -m worked_slicer.reseal_hra "$PRE_HRA_RELEASE" "$FRESH_HRA_OUTPUT"
uv run python -m worked_slicer.reseal_ct s1233 "$HRA_RELEASE" "$FRESH_ABDOMINAL_OUTPUT"
uv run python -m worked_slicer.reseal_ct s1127 "$ABDOMINAL_RELEASE" "$FRESH_NECK_OUTPUT"
```

The exact-mesh reconciliation seal advances four Worked declarations from the
verified `21c5e9e4` playback packages. Assemble the baseline player and its route
index from that commit using the standard Discovery and Worked preparation,
including the standalone fetal exterior controls. The [resealer](../worked_slicer/reseal_duplicates.py)
verifies that index, every served file and the unchanged pathology scenes before
writing the refreshed archives. The canonical meshes retain the original
disposition, placement, paths and bytes in playback.

```sh
uv run python -m worked_slicer.reseal_duplicates "$BASELINE_PLAYER" \
  "$BASELINE_ROUTE_INDEX" "$FRESH_WORKED_OUTPUT"
```

For the earlier combined local seal at its source revision, use the package in the [Wave 5 closeout bundle](../../../records/campaigns/ultrasound-refinement/wave-5-closeout.md). Match its catalog and catalog shards against the tracked files and verify the three archive identities against the current tracked receipt before copying the ZIPs into this directory. The current receipt records the relocated source inputs. The Wave 5 receipt and its source paths remain available at `23465228` (compact landing) and `bc7685d4` (Wave 5 branch). The Gallery build verifies each ZIP and its entries again. Keep the complete [Wave 5B checkpoint](../../../records/campaigns/ultrasound-refinement/wave-5b/README.md) available for rollback.

The earlier Wave 5A context uses the pinned archival collection through its pre-closeout source revision. From that checkout, restore the [Object Library collection](../../../transport/collection-archives.json).

```sh
uv run python transport/tools/restore_collection.py ultrasound-gallery-worked
```

The ordinary [Gallery build](../../../sites/anatomy-gallery/README.md#restore-and-build-locally) checks the restored archives, every archive entry, reused media identity and declared route before sealing the packed Worker manifest. [Wave 4B verification](../../../records/campaigns/ultrasound-refinement/wave-4b/README.md) covers archive replay, rights, the actual visits and local failure paths.

## Rebuild the canonical local packs

Use the [combined replay procedure](../../../records/campaigns/ultrasound-refinement/wave-5-closeout.md#replay) with the signed cumulative Wave 5C–5E overlay and the retained Wave 5B packed release and Worked package. Compare the result to the tracked catalog and receipt before installing its ZIPs.

For an exact Wave 5B rollback replay, run from the retained Wave 5 source checkout at `bc7685d4` or the compact landing at `23465228`. Use the retained Wave 5B Batch 3 candidate with its verification directory, the pinned Wave 5A packed release, and the retained Wave 5A and Wave 5B Worked packages. The canonical freezer checks the [approved scopes and drawer retirements](../../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) and reproduces the frozen Wave 5B package.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
uv run python -m worked_slicer.canonical "$ACCEPTED_OVERLAY" "$WAVE_5A_RELEASE" \
  "$WAVE_5A_WORKED_PACKAGE" "$FRESH_OUTPUT" \
  --legacy-wave-5b-package "$WAVE_5B_WORKED_PACKAGE"
```

For the historical 5C-only rehearsal, use the [preparation procedure](../../../records/campaigns/ultrasound-refinement/wave-5c/closeout-preparation.md#replay) from its tested source revision.

## Rebuild the historical source packs

In the historical checkout, build the study with `--gallery-worked` and the existing [study replay inputs](../README.md#replay), including the registered AAA acquisition bundle. Pass the resulting compact study and a verified Gallery standalone player tree to the package freezer with a fresh destination. Compare the receipt and route inventory against that checkout.

```sh
uv run python sites/anatomy-gallery/tools/ultrasound_worked.py "$ASSEMBLED_WORKED" "$STANDALONE_PLAYER" "$FRESH_OUTPUT"
```
