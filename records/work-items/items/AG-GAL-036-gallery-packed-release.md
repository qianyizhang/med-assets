---
description: Build a reproducible Gallery release for Site delivery, offline preview and independent recovery.
scope: Gallery public asset delivery and release recovery
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-036
work_status: done
work_kind: build
added: 2026-11-30
tags: gallery, transport, repository
depends_on: none
---

# AG-GAL-036 · Build the Gallery release once for playback and recovery

**Delivery · 2026-11-30.** The packed release is live as public Gallery v14. The independent Object Library restore passed and frozen v10 remains the rollback. Existing recovery objects and source playback archives remain retained.

**Outcome.** Ship the existing URLs, models, frames, worked exams, evidence and teaching receipts from one immutable pack format. Local preview and the deployed Worker use the same route resolver. A portable player folder is available on request. The complete release can be restored and played offline.

**Baseline.** This handoff was checked against med-assets `fbc7a6d`. The [publication record](../../../sites/anatomy-gallery/snapshot-reference.json) keeps the v10 rollback under `frozenV10Publication`, Site `appgprj_6aed57a59dc88191a981c07e56d283e7`, publication commit `ae6c41ffe395e7f4cb9bf21eb7aec52e081d39f9`. Confirm the actual deployment, owner state and rollback target before cutover. “v12” names the candidate in this handoff. Record the actual version assigned at publication.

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

**Operator guides.** The [Gallery README](../../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player), [standalone source package](../../../experiments/ultrasound-sweep/gallery-discovery/README.md), [worked-exam source package](../../../experiments/ultrasound-sweep/gallery-worked/README.md) and [transport guide](../../../transport/README.md#gallery-release-recovery) describe packed preview, source replay, restore, portable export and staging. The Gallery README retains the frozen v10 rehearsal.

## Local candidate receipt

Two fresh offline bootstraps from the hydrated checkout, verified playback ZIPs and hash-checked delivery cache produced manifest SHA-256 `481c97c99e99a4dc49a55214997017afac085702475eee169e04eef8cad170d4`. The tested implementation was built on work-item revision `5eeba9c`. The release bundle, verified inventories, Sites package and local test evidence are under `.artifacts/ag-gal-036/`. Review that scratch bundle after 30 days. Retain the selected release and its evidence while destination qualification is open.

| Measurement | Local result |
| --- | --- |
| Routes and media | 9,754 routes, including 6 local-only routes. 6,369 public members, 1,503,974,906 bytes. |
| Site pack inventory | 1,622 packs, 1,503,974,906 bytes. The largest is a 42,497,262-byte singleton. Sites manages the hosted HTML and snapshot separately. |
| Independent backup inventory | 1,624 objects, 1,531,596,771 bytes including the exact manifest and offline HTML. A clean local restore verified the inventory and replayed without the built project. |
| Generated client output | 534,137,270 bytes loose and 23,298,869 bytes packed. The client and public output contain no loose player tree. |
| Packaged Worker | The same Sites source packager and deterministic Python gzip level 9 yielded 566,982 bytes for the loose Worker and 1,046,131 for the packed Worker, an increase of 479,149 bytes. The packed module is 4,723,931 bytes uncompressed, SHA-256 `93477cf148a910bf0fa275240c8cf6e0bf686720c83b8106f2f81ee7b050bb75`. |
| One frame edit | A controlled edit to pregnancy late-presentation section 30 changed one 1,409,182-byte pack. The oversized sweep fixture kept later frame windows unchanged when the first overflowed. |
| One model edit | A fixture vertex edit to the 7,401,468-byte first bronchial fork GLB changed one 7,401,504-byte singleton. The other 555 geometry routes retained their slices. A separate sub-8 MiB fixture verified that a public read route and player alias of the same export reuse its singleton across revisions. |
| Browser latency | Apple Silicon, Chrome 158 and five interleaved runs per build with a fresh context, disabled browser cache and warm local file cache. First decoded frame medians were 79 ms loose and 71 ms packed, with ranges of 60–97 ms and 53–100 ms. The 8.2 MB heart rendered in 156 ms and 157 ms at the median, with ranges of 147–182 ms and 147–188 ms. Both builds sent the exact 15,726-byte scan frame. Local variation overlaps. |

The generated Workers and two-origin browser rehearsals passed against the packed candidate and frozen v10. The packaged Worker passed bookmark replay and the exact FDI31 download. The restored release and separate static export passed sweep scrubbing and a worked chapter/report with off-origin requests denied and the study server stopped. The restored release also rendered the heart. An unchanged pack reused verification. A same-length edit outside a warmed range returned 503, and explicit restore returned the original slice with 206 in the same process. Removal, restore and interrupted restore retry passed. The full Gallery browser suite passed, including all 32 worked exams and 410 chapter links. The repository offline, AssetKit and protected runtime gates passed.

The local staging fixture accepted every required Site pack key with a freshly generated allowlist. It verified exact bytes for a sweep pack and rejected conflicting metadata and unlisted keys. The deployed receipt below records the completed destination checks. The matching packaged snapshot is `41141aef81fa7aa28a055ee275b42f35a8f52c5b2c60eef0109c0c21b6ae487d`, identical to the v10 pin. The packaged hosted HTML is `7b488cff6d234437a13568ea6a022b09308b3ec50e76ee6108f6a44471f8e01d`. The manifest pins the framework, framework backup, source seed and offline HTML. The frozen rollback source is `ae6c41ffe395e7f4cb9bf21eb7aec52e081d39f9` at saved version 10. Confirm the actual rollback target and owner state before any promotion.

## Production receipt

[Gallery v14](https://med-assets-model-survey.landy123007.chatgpt.site/) serves the exact packed Worker qualified in `e13e866`. The [publication record](../../../sites/anatomy-gallery/snapshot-reference.json) holds the Sites commit, saved version, deployment, source and Worker hashes, owner environment revision, backup locator, and frozen v10 rollback. The public audience, recorded snapshot, and owner presentation revision passed readback. The temporary v13 bridge served v10 while staging and its former token receives 404 on v14.

| Destination | Reconciliation and acceptance |
| --- | --- |
| Gallery Site R2 | Reused 1,423 packs and the hosted snapshot. Uploaded the 199 missing packs (374,547,137 bytes) and one hosted HTML object (23,298,956 bytes). Exact readback passed for every uploaded object and the final metadata probe found all 1,624 required objects. |
| Independent Object Library | The release namespace was empty. One multipart archive carries the exact manifest and pack files, including offline HTML. Its returned key, 1,532,852,224-byte length and SHA-256 are in `livePublication.backupArchive`. The upload resumed within the same session. The independent archive download matched its pin, the manifest and every pack verified, and the restored loopback served the exact frame, range and worked page. |
| Live visitor and owner checks | Browser sweep and worked-exam playback passed, along with the local-only dental transcript fallback and heart structure selection. Live HTTP checks passed for the qualified client module, study API, snapshot, presentation state, exact frame, member-relative 206 response, large model range, cardiac receipt identity and a retained v10 model URL. |

Use the recorded Object Library locator and the [archive recovery procedure](../../../transport/README.md#gallery-release-recovery) for a fresh offline restore. Keep provider receipts and integrity metadata for clean uploads. Use independent readback after an interrupted transfer or for a named recovery qualification.
