# Ultrasound review contracts

Edit the [review](schemas/ultrasound-review-v1.json) and [sweep](schemas/workbench-sweeps-v1.json) schemas, then regenerate the Python and TypeScript bindings from the repository root. The generator rejects unsupported schema keywords.

```sh
uv run python tools/generate_workbench_contracts.py
npm ci
uv run --offline --no-sync python tools/verify.py offline
```

The offline check rejects stale bindings and runs the same [positive and negative fixtures](fixtures.json) through both validators. Use the repository's Node 24 and locked Python environment.

## Regional volumes

`VolumetricManifest` version 2 requires each region to include `orientation`
and `sweeps`. Each sweep binds one preset ID in that region and records
contact, beam, width, window and optional seating at every station. Its
zero-based target names the anchor. `RegionalBundle` checks the orientation
basis, coverage, target, continuity and station geometry. The browser reads
the same [schema](schemas/ultrasound-review-v1.json) via `VolumetricDocument`.

`LegacyVolumetricManifest` reads issued version 1 files for historical replay.
The [orientation table](../../packages/ultrasound-runtime/regional/regional-orientation.json)
supplies authoring inputs and the legacy camera fallback. Version 2 viewers
use the embedded directions. See [study preparation](../../sites/workbench/README.md#prepare-a-guided-study).
