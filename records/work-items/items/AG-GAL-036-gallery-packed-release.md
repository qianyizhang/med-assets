---
description: Build a reproducible Gallery release for Site delivery, offline preview and independent recovery.
scope: Gallery public asset delivery and release recovery
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-036
work_status: wip
work_kind: build
added: 2026-11-30
tags: gallery, transport, repository
depends_on: none
---

# AG-GAL-036 · Build the Gallery release once for playback and recovery

**Handoff · 2026-11-30.** The design is accepted and local implementation is underway. Release qualification is pending. Site R2 writes, Object Library writes, promotion and deletion remain on hold pending their respective authorization.

**Outcome.** Ship the existing URLs, models, frames, worked exams, evidence and teaching receipts from one immutable pack format. Local preview and the deployed Worker use the same route resolver. A portable player folder is available on request. The complete release can be restored and played offline.

**Baseline.** This handoff was checked against med-assets `fbc7a6d`. The [publication record](../../../sites/anatomy-gallery/snapshot-reference.json) identifies the recorded v10 rollback under `livePublication`, Site `appgprj_6aed57a59dc88191a981c07e56d283e7`, publication commit `ae6c41ffe395e7f4cb9bf21eb7aec52e081d39f9`. Confirm the actual deployment, owner state and rollback target before cutover. “v12” names the candidate in this handoff. Record the actual version assigned at publication.

## Release contract

| Decision | Required behavior |
| --- | --- |
| Pack bytes | Concatenate exact payload bytes in stable owner/member order. The pack key is `assets/sha256/<sha256-of-pack>`. A one-member pack has offset zero and the original file digest. There is no archive header or decompression step. |
| Manifest | Version and pin a complete release manifest. Use three tables. Each route records its member identity and HTTP metadata. Each distinct public member records its pack reference, offset and length once. Each distinct pack records its SHA-256 and size once. Aliases, including player directory index routes, resolve through the same member entry. Derive the upload inventory and portable export from this mapping. Keep local paths and physical pack keys out of public route discovery. |
| Model ownership | Give each independently versioned model export a one-member pack at any size. Determine ownership from its package or export declaration, including when the same bytes also appear under a player URL. Keep geometry authored and revised with a single sweep under that sweep’s owner. Shared geometry, runtime, worked-exam material and Gallery evidence use their declared owners. |
| Pack boundaries | Keep frames for a sweep together through **32 MiB**. Above that limit, split using stable frame-number groups. Scope additional splits to the overflowing group so an early edit does not shift later groups. An indivisible member above 32 MiB occupies a one-member pack. |
| Indexed writes | Every digest admitted by the [public index](../../../sites/anatomy-gallery/app/src/content/assets/delivery-index.json) gets a one-member pack at its existing key. All read aliases of that digest reuse it. Preserve the current PUT checks and authorization. A digest admitted only for a read route gives no write access. |
| Local-only material | Keep the existing local-only route policy and local verification. Exclude those payloads from public delivery, its backup and the portable player export. Treat conflicting public and local-only declarations as a build error. |
| Reproducibility | Build from pinned content and declarations. Bucket contents and the paused upload can affect which verified packs need transfer, never the layout. Supersede the earlier ZIP and 512,000-byte packing proposal. |

## Implementation handoff

1. **Build.** Start at [framework assembly](../../../sites/anatomy-gallery/tools/framework.py), [discovery preparation](../../../sites/anatomy-gallery/tools/ultrasound_discovery.py), [worked preparation](../../../sites/anatomy-gallery/tools/ultrasound_worked.py) and the [Library compiler](../../../sites/anatomy-gallery/tools/compile_library.mjs). Reuse their byte, rights, route and teaching checks. Resolve all required public bytes, including delivery-only artifacts, before sealing the release. Verify each member slice and pack against its digest and length. Reject conflicting routes, unsafe paths, invalid offsets and unresolved inputs. Emit the manifest and packs outside client output. Eliminate the ordinary build's loose player trees in both `public/` and `dist/`.
2. **Serve.** Use the editable [release handler](../../../sites/anatomy-gallery/app/src/content/shared/release-delivery.js) and [asset reader](../../../sites/anatomy-gallery/app/src/content/shared/asset-delivery.js). A full member GET reads exactly its slice. A member range starting at byte N reads at pack offset + N and ends within the member. Stream the body. Preserve member-relative status, length, ETag, cache policy, CORS, sandbox and disposition headers, query handling, HEAD, OPTIONS, conditional requests and unavailable responses. Validate pack identity metadata and bounds before serving. Keep the pinned framework's protected files and Sites-managed HTML, snapshot and owner-state contracts intact.
3. **Preview and restore.** Point [loopback preview](../../../sites/anatomy-gallery/tools/preview_gallery.mjs) at the selected local release and keep normal preview offline. Verify each local pack on first access. Cache successful verification against the pack digest and the identity and change timestamps of the opened file. Reverify on replacement or modification, including a same-length edit. For an unchanged pack, seek and stream only the requested range. A missing or corrupt pack returns 503 with a local diagnostic naming its digest and the restore command. One explicit invocation restores all missing or corrupt packs for the pinned manifest, verifies digests and installs replacements atomically. An interrupted restore can resume.
4. **Export on demand.** Materialize the public `ultrasound-player/` route tree from verified member slices into a fresh destination. Include standalone sweeps and worked exams, relative URLs, shared runtime and dependencies, credits and licenses. Verify exported hashes and launch it with an ordinary static HTTP server. Full Gallery preview continues through the pack reader.
5. **Back up.** Record the exact release manifest and identical pack bytes in the independent Object Library under its [recovery policy](../../../transport/README.md#artifact-backups). Record the matching Site build and framework/seed recovery pins so a fresh checkout can start the intended offline Gallery. Retain source-only inputs, recipes, provenance and licenses under their current owners. Existing playback archives become retirement candidates only after both an independent offline playback restore and a full source rebuild succeed.

## Acceptance before resuming publication

| Check | Evidence to record |
| --- | --- |
| Identical and edited inputs | Two fresh builds from identical pinned inputs yield identical manifest and pack identities. In a controlled fixture, replace one frame and update its input pin. Only the owning pack and referring release metadata change. Repeat with an oversized split sweep. A retained prior release still plays offline. |
| Model update | Build a fixture with two independently versioned meshes below 8 MiB, outside the public write index. Expose one through both a model route and a player alias. Change only that export and rebuild. Both routes must resolve to its new one-member pack. The other mesh keeps its pack digest, and the media upload delta contains only the changed export. |
| Storage and HTTP contract | Exercise the **generated Worker** with only declared deployment objects. Verify a frame, a worked page, Library evidence, indexed aliases and a large one-member model. Check full bytes, first and last byte ranges, invalid ranges, HEAD, OPTIONS, conditional GET and indexed PUT admission/reuse/conflict. A missing pack, wrong identity or out-of-bounds slice must fail closed. Check local-only behavior separately. |
| Offline and portable use | Run candidate preview with network denied and the study server stopped. Exercise sweep scrubbing, a worked chapter/report and a large model. Remove a fixture pack, observe the digest in diagnostics, explicitly restore, then retry offline. Exercise the standalone and worked flows from the static export on a separate plain HTTP origin. |
| Preview after a disk edit | Warm a pack and request a short member range twice. Assert exact bytes and a single full pack verification. Change bytes elsewhere in the pack while preserving its length. The same range request must now return 503. Run explicit restore and retry that URL and range in the same preview process. Require 206, the expected member-relative range and the original bytes. |
| Existing gates and rollback | Run `uv run python tools/verify.py offline`, the generated protected-runtime check and the [Gallery recipe and browser gates](../../../sites/anatomy-gallery/README.md#recipes-and-checks). Update [the two-release verifier](../../../sites/anatomy-gallery/tools/verify_release_builds.mjs) to use packed candidate bytes and translated ranges. Run it against separate candidate and frozen v10 projects and previews. Keep frozen release behavior scoped to its own artifacts. |
| Footprint | Record route count, unique member bytes, pack count/bytes, largest pack, generated output size and the upload delta for one changed frame. Compare the compressed size of the actual packaged Worker with a baseline built using the same packaging and compression settings. Record both sizes and the difference. |
| Playback latency | Check that only the requested frame bytes reach the browser. Compare cold first visible frame and first rendered large model against a matched baseline. Report environment, cache state and variation. Confirm actual live behavior after authorized promotion. |

**Release checkpoint.** Present the tested revision, manifest digest, verification results and rollback identity. Reconcile the exact pack inventory against each destination. Report missing pack count and bytes separately for Site R2 and Object Library. Reject conflicting sizes or digest metadata. Demonstrate that the selected sync path accepts the required keys. The paused uploader used a frozen allowlist. The public-index uploader has a separate bounded contract.

**Promotion.** Under authorization, transfer the missing packs and verify a fresh restore of the exact manifest and packs from the independent Object Library before promotion. Publish the qualified custom Worker using the [existing Site procedure](../../../sites/anatomy-gallery/README.md#publish). Verify live playback, a member range, a large model, a retained v10 address and owner state. Record deployment and saved version. Preserve rollback objects and review cleanup separately under [retention](../../../docs/WORKFLOW.md#retention).

**Documentation at cutover.** Update the [Gallery README](../../../sites/anatomy-gallery/README.md) and [standalone discovery README](../../../experiments/ultrasound-sweep/gallery-discovery/README.md), which currently direct users to keep the loose player tree. Update the [worked package README](../../../experiments/ultrasound-sweep/gallery-worked/README.md) and [transport guide](../../../transport/README.md) with the implemented preview, explicit restore, portable export and backup commands. Keep the frozen v10 rehearsal instructions available for rollback.
