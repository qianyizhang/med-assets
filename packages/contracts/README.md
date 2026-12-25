# Regional ultrasound contracts

Edit the [regional schema](schemas/ultrasound-review-v1.json), then regenerate the Python and TypeScript bindings from the repository root. The generator rejects unsupported schema keywords.

```sh
uv run python tools/generate_workbench_contracts.py
npm ci
uv run --offline --no-sync python tools/verify.py offline
```

The offline check rejects stale bindings and runs the same [positive and negative fixtures](fixtures.json) through both validators. Use the repository's Node 24 and locked Python environment.

## Development benchmark

The [Protocol View schema](schemas/protocol-benchmark-v1.json) supplies Python types and validators for [local comparisons](../../docs/ultrasound/protocol-benchmark.md). It imports shared identities from the regional schema. The Node tests check the same fixtures in a separate validator and ensure the browser rejects benchmark contracts. Only regional definitions generate TypeScript bindings. Regenerate both sets with the command above.

## Session and volumes

`WorkbenchSession` accepts only read-only standalone sessions with an explicit study digest. The server sends null values for the historical family and sandbox fields. The retired qualification reports and packed tour schemas belong to their original source revision.

`VolumetricManifest` version 2 requires each region to include `orientation`
and `sweeps`. Each sweep binds one preset ID in that region and records
contact, beam, width, window and optional seating at every station. Its
zero-based target names the anchor. `RegionalBundle` checks the orientation
basis, coverage, target, continuity and station geometry. The browser reads
the same [schema](schemas/ultrasound-review-v1.json) via `VolumetricDocument`.

`GuideStudy` and `GuidePreset` describe the standalone learner projection. The [selected build](../../sites/workbench/delivery/README.md#build-the-release-candidate) verifies the private source before projecting it. Pack hashes replace the private payload claims. Only the standard presets and corresponding sweeps remain. Scanner continues to use the full study.

`LegacyVolumetricManifest` reads issued version 1 files for historical replay.
The [orientation table](../../packages/ultrasound-runtime/regional/regional-orientation.json)
supplies authoring inputs and the legacy camera fallback. Version 2 viewers
use the embedded directions. See [study preparation](../../sites/workbench/README.md#prepare-a-guided-study).
