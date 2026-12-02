# Promote shared runtime code into maintained modules

**Python verification and orchestration implemented.** Gallery assembly and Workbench release preflight share the [Worked file verifier](../../src/med_assets/ultrasound/catalog.py) and [standalone player checks](../../src/med_assets/ultrasound/player.py). The [AssetKit ultrasound package](../../src/assetkit/ultrasound/) owns repository-side inventory, metadata, and Worked scope checks. Hosts supply the repository or declared input paths. Frozen acquisition generators and their hash-pinned dependencies retain their original locations.

The [Ultrasound Anatomy lesson](../../lessons/ultrasound-anatomy/README.md#worked-visits) owns the authored visits and visit-specific browser inputs. Historical capture and generation scripts stay with their recorded experiment checkout. Move the shared browser player to `packages/ultrasound-runtime/`. Gallery owns release composition and Workbench owns its local display and staging.

Develop this independently of package relocation. Verify installed imports and delivered playback before retiring each old entry point. Keep historical receipts pinned to their producer revisions. Reseal the current Worked receipt following the established [compaction precedent](../../records/campaigns/repository-compaction.md).

The [Body Systems lesson](../../lessons/body-systems/README.md) owns the maintained render and export workflow and the teaching-media checksum list. Fresh export verifies the scene bindings and reconstructs the approved WebPs. Original receipts retain their historical identities, and the dated viewer remains in Git.

Promote repeated recipe code when maintained callers can share an interface and their outputs verify. Co-located asset-specific recipes and historical replay retain their owners. The [architecture spec](../architecture/location-independent-packages-spec.md) defines the proposed interfaces and acceptance checks.
