# Worked mesh delivery

The three mid-pregnancy visits share models while keeping their own placements. The [Gallery packer](../../../sites/anatomy-gallery/tools/worked_delivery.mjs) derives each part's membership from the [issued Worked package](../../../experiments/ultrasound-sweep/gallery-worked/README.md). A shared name or a similar shape never selects a replacement.

## Packing

- A model is identified by SHA-256. Its exact set of consuming visits determines its group. Groups split at 8 MiB decoded.
- The packer orders members by digest, transforms 32-bit words reversibly and gzips the group. It checks the decoded bytes against the originals before sealing.
- A registered sweep page carries a group digest, compressed size and ordered part indices for each group. The indices point back to the original record for file names, byte identities and placements. The page's import map selects the two geometry readers with a local fetch binding.
- The original JavaScript and native geometry keep their issued routes for ordinary chapters, direct downloads, offline inventory and review. The compressed groups add release storage.

## Playback

The [reader](reader.js) verifies the compressed body, bounds inflation and verifies every recovered slice before returning private bytes. Within a document, concurrent callers share a read. Cancelling one caller leaves the others active. A failed read can be retried.

Only verified compressed groups enter the browser's `gallery-worked-mesh-v1` cache. Keys include the content hash. If storage is blocked, the same checks apply to network reads. A damaged entry is evicted. A bad replacement reaches the player's missing-anatomy handling. Retry restores the selected chapter and frame.

## Changing delivery

The [lock](../../../sites/anatomy-gallery/worked-delivery.lock.json) fingerprints the exact changed source pages and their delivered pages, modules and groups. The [release verifier](../../../src/med_assets/ultrasound/delivery.py) checks both pins before comparing the complete source set to the issued catalog.

A mismatch stops packing and prints the proposed pins. For a deliberate change, review the source and output differences, then try the proposed lock in a fresh local build. Run the [packed browser checks](../../../sites/anatomy-gallery/README.md#packed-ultrasound-checks) and compare the [chapter inventory](../../../docs/ultrasound/asset-map.md#inventory-replay-and-checks) from the packs and the portable export. Commit the lock with the change. Run the [delivery tests](../../../sites/anatomy-gallery/tools/worked_delivery.test.mjs) to check reconstruction, invalid groups and cache behavior.
