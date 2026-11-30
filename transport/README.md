# Asset storage and delivery

## Storage policy

**Model A (Lean Hybrid):** Each binary class has one primary owner so derived packs and cold archives are not uploaded to both Git LFS and R2:

| Layer | Owns | Boundary and recovery |
| --- | --- | --- |
| **Git (plain text)** | Code, recipes, `asset.record.json`, reviews, manifests, SHA-256 receipts, docs | Source of truth for paths, hashes, licenses and provenance. No derived ZIPs or multi-MB audit dumps. |
| **Git LFS** | Active canonical working sources only (e.g. `.mesh`, active `.glb`, small `.webp` review witnesses) | Recover with `git lfs pull` and verify [payload integrity](../docs/WORKFLOW.md#verification). Do **not** add new derived `.zip` playback packs or cold bulk archives to `.gitattributes`. |
| **R2 Object Library** | [Cold collection archives and derived playback packs](#artifact-backups) pinned in [collection-archives.json](collection-archives.json) | Upload once with verified SHA-256 readback and restore on demand via `restore_collection.py`. Target home for assembled Gallery playback ZIPs (`gallery-discovery/*.zip`, `gallery-worked/*.zip`) and cold heavy sources. |
| **Anatomy Gallery Site R2** | [Public on-demand downloads](#public-r2-downloads) at `/assets/<sha256>/<name>` | Immutable hash-addressed browser delivery backed by [delivery-index.json](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json) and [fetch_asset.py](tools/fetch_asset.py). |
| **Independent full-tree backup** | Complete committed snapshot plus hydrated binaries | R2 Object Library carries no retention or deletion recovery guarantee. Maintain one independent private or offline copy verified with [backup_check.py](../docs/BACKUP_CHECK.md). The experimental Drive sync coordinator remains frozen. |

> **Current storage:** Gallery models with public download routes retain their Git LFS and Gallery Site R2 copies. Gallery ultrasound playback packs and eligible historical review stills use the Object Library collections below. The cardiac study’s noncommercial BSE reference ZIP and the active large masters remain in Git LFS. [AG-GAL-034](../records/work-items/items/AG-GAL-034-compact-lfs-and-repo-hygiene.md) records the compaction and the pending local scratch cleanup.

### Git LFS lifecycle governance

1. **Admission** · Admit only active canonical working assets (`.mesh`, active `.glb`, small active `.webp` consumed by Gallery or lessons). Never track `*.zip` packs, derived playback bundles or raw staging outputs in Git LFS.
2. **Size and cold-master cap** · Files `>= 10 MB` (especially `.blend` masters, raw scan volumes and dense source-candidate `.glb` files) require either an active consumer pin in AssetKit/Gallery or archival in [collection-archives.json](collection-archives.json) instead of live LFS.
3. **Campaign-closeout stills** · Review `.webp` witnesses may live on a working branch during an active wave. At wave closeout, keep only compact `.json`/`.md` receipts and Gallery-displayed stills in live LFS, and bundle bulk per-frame or legacy witness screenshots into a pinned R2 collection archive.
4. **Supersession** · When a lighter or refined export replaces a heavy one (`> 5 MB`), check readers with `uv run python tools/verify.py retained <path>` and move unconsumed superseded payloads out of live LFS into a cold collection archive in the same closeout slice.
5. **Automated guardrail** · `tools/verify.py offline` enforces [transport/lfs-policy.json](lfs-policy.json), rejecting unexempted `*.zip` LFS entries, unexempted LFS files `>= 15 MiB`, size growth beyond exempted bounds and stale exemptions. Use `uv run python tools/cleanup_local.py` for read-only local scratch audits.

## Public R2 downloads

- **Gallery release** · Put an exact copy of every 3D export selected for an active gallery entry or published for viewing or download in the Anatomy Gallery Site's R2 bucket before the entry goes live. The gallery references the hash-addressed copy and Git / Git LFS retains the canonical export.
- **URL** · Public HTTPS through the existing Site Worker at `/assets/<sha256>/<name>`. The [asset index](https://med-assets-model-survey.landy123007.chatgpt.site/assets/index.json) lists downloadable aliases, hashes and sizes. The [Git-pinned fetcher](tools/fetch_asset.py) retrieves and verifies these objects.
- **Acceptance** · Verify size and SHA-256. The fetcher checks Git-pinned identity, serves valid cached/local bytes and refuses corrupt caches, redirects, changed encodings, symlinks and concurrent edits. Hydration requires a matching pointer and preserves permissions.
- **Recorded coverage** · 694 objects / 976,485,579 bytes verified on 2026-11-06 at `503c33f1dadf403faaec373c1a11a8b40dc523d6`: 689 LFS and five Git blobs ≥1 MB. Index then held 1,001 routes including previews and the frozen framework backup. Upload authorization closed. [Site recovery](../sites/anatomy-gallery/README.md).

```sh
curl --fail -o kidney_left.glb \
  'https://med-assets-model-survey.landy123007.chatgpt.site/assets/d2139a88cf85b70bdd7981e6134841faff99fcf18d7a480f04224d7e74c73c28/kidney_left.glb'

python3.12 transport/tools/fetch_asset.py models/kidney_left/exports/metadata-cleanup-r01/kidney_left.glb --hydrate
```

For the two archived trachea r06 SVG projections, use `fetch_asset.py` with
`--commit 503c33f1dadf403faaec373c1a11a8b40dc523d6` and either original repository
path under `reviews/trachea/2026-10-29-open-airway-r06/`. The delivery index
retains the original digest routes and the dated migration receipt. For offline
recovery, [restore the exact SVGs from the local Brotli copies](../reviews/trachea/2026-10-29-open-airway-r06/README.md#restore-the-exact-svgs-offline).

## Legacy file addresses

A consumed model or evidence URL must return its expected media, byte size and SHA-256. Keep original evidence bytes while active readers need them, including when Gallery uses a WebP display copy. For compressed transport entries, verify both the recorded transport and decoded identities. A delivery-index match establishes a recorded copy. Live responses need their own checks. [Display images](../docs/gallery/design.md#display-images)

The [guarded LFS downloader](tools/lfs_transport.py) permits same-origin redirects within its source rules and refuses cross-origin redirects. Preserve a compatible exact-byte response on the original host until its consumers pass a reviewed replacement or retirement. Keep manifests used for download, recovery or integrity checks. The Git-pinned Gallery fetcher above refuses all redirects.

Page handoffs can coexist with continued file delivery. The [Head & Neck shutdown decision](../records/work-items/items/AG-GAL-008-retire-head-and-neck-host.md) and [Airway retention decision](../records/work-items/items/AG-GAL-014-compact-delivery-and-recovery.md#decision--retain-the-public-airway-downloads) identify original files still required after the released handoffs. The [collection readback](../records/work-items/items/AG-GAL-015-verify-static-reviews.md#2026-11-22-collection-checks) records remaining Verification, Dental and Body & Heart consumers. Before retiring their backing, check full responses against the pins and exercise the affected download or recovery entry point. Restore original mappings and bytes together on failure, then repeat those checks. [Page handoffs and rollback](../docs/gallery/routes-and-api.md#legacy-page-handoffs)

## Artifact backups

Back up other important retained artifacts with the [R2 Object Library](https://r2-object-library.landy123007.chatgpt.site/). Examples include unique build and recovery bundles, release archives and evidence that would be costly to recreate. Use this public service only for artifacts cleared for public access. Use approved private storage for restricted material.

Record the source revision, object key, byte size, SHA-256 and restore steps with the owning package. Verify a fresh download before counting the backup as recoverable. For multi-file archives, record and check member hashes on restore. [Teaching media backup example](../sites/body-systems-survey/README.md#restore-the-media)

### Restore an archived collection

The [archive index](collection-archives.json) pins each ZIP by immutable Object Library key, size and SHA-256. The collection declares an embedded member manifest or a pinned external checksum list, with original paths and attribution. The original Gallery downloads keep their exact addresses. The teaching-media collection has a [source and recovery record](../sites/body-systems-survey/README.md#restore-the-media).

| Collection | Contents | When to restore |
| --- | --- | --- |
| `teaching-media` | 327 teaching and recovery files, including 13 dental result files | Restore the full survey or use `--subset dental-image26` for the six films and companions |
| `hra-replay-sources` | Ten HRA source GLBs and their credit records | Before running the derivative packages' source replay or source-byte audit |
| `bronchial-trial-plates` | Eight r13/r14 comparison plates, attribution and measurement records | To inspect the full simplification trial; the first-fork plate remains in Git |
| `ultrasound-gallery-discovery-01` through `ultrasound-gallery-discovery-05` | 28 standalone playback ZIPs across five collections | [Restore the standalone sweep packs before building the candidate](../experiments/ultrasound-sweep/gallery-discovery/README.md#restore-the-playback-packs) |
| `ultrasound-gallery-worked` | Worked exam and AAA acquisition ZIPs | [Restore the worked-exam packs before building the candidate](../experiments/ultrasound-sweep/gallery-worked/README.md#restore-the-playback-packs) |
| `ultrasound-legacy-reviews` | Two modeled carotid documentation plates | [Restore the original comparison figures](../experiments/ultrasound-sweep/carotid-survey/README.md#restore-the-two-documentation-plates) |
| `historical-reviews-2026-01` | Historical figures from seven review packages | Restore the original figures before inspecting an archived review or recomposing its plates. The [Slice 34B result](../records/work-items/items/AG-GAL-034-compact-lfs-and-repo-hygiene.md#slice-34b--cold-lfs-compaction) lists the packages. |

From the repository root, run `python3.12 transport/tools/restore_collection.py hra-replay-sources` or substitute the other collection name. For an offline restore, pass `--from-zip PATH`. Use `--output DIRECTORY` to restore into an empty tree. The command verifies the ZIP and member digests, installs missing payloads at their original paths, and refuses conflicting bytes.

The Workshop and Cardiac Atlas base-color and normal PNGs restore directly from their retained GLBs. Run `python3.12 tools/restore_textures.py workshop` or `python3.12 tools/restore_textures.py cardiac` from a hydrated checkout. These exact bytes are verified against the [original import checksums](../sources/imports/SHA256SUMS).

## Add or reverify R2 copies

### Upload acceptance

- **Routine local uploads** · On the user's Mac, record successful upload of the intended asset as verified. Use a separate download for an explicit remote byte or restore check, or when a guarded workflow requires one.
- **Consumer changes** · Exercise the affected consumer when the change is to a live route, download action or recovery flow.

| Goal | Acceptance |
| --- | --- |
| Reviewed candidate | [Planner](tools/r2_migration.py) verifies exact selected Git or hydrated LFS paths at checkout HEAD. Review paths, rights and disclosure scope. |
| Valid public delivery | [Delivery index](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json) declares immutable routes and current aliases. The Worker enforces hash, size, MIME/extension, attachment safety and object bounds. |
| Bounded upload | [Uploader](tools/r2_upload.mjs) checks the plan against the approved index and checkout HEAD. It uses short-lived hidden-stdin or in-memory authorization and includes anonymous byte readback. |
| Failure and resume | HTTP, quota, permission or integrity failure stops after the active group. Explicit resume rechecks readback and preserves verified uploads. Budgets, providers and permissions require their own authority. |
| Closeout | Close asset-upload authorization and redeploy the same saved version with owner environment and audience intact. Confirm coverage and consumers before retiring any old copy. |

- **Provider limits** · [Workers request limits](https://developers.cloudflare.com/workers/platform/limits/) · [R2 upload methods](https://developers.cloudflare.com/r2/objects/upload-objects/).

### Plan and preflight a transfer

1. From the repository root, choose exact tracked sources cleared for this delivery. Repeat `--path` for each. Keep each plan within 32 selected paths and 64 MB of selected file bytes. Use a fresh ignored directory.

   ```sh
   mkdir -p .artifacts/r2-transfer
   python3.12 transport/tools/r2_migration.py \
     --path models/kidney_left/exports/metadata-cleanup-r01/kidney_left.glb \
     --plan-output .artifacts/r2-transfer/plan.json \
     --catalog-output .artifacts/r2-transfer/delivery-index.json
   node transport/tools/r2_upload.mjs --check .artifacts/r2-transfer/plan.json \
     .artifacts/r2-transfer/delivery-index.json
   ```

2. Review both files. The plan lists the selected local source and exact digest, name, size and media type for each upload. Identical digests transfer once. The catalog preserves the historical `repositoryPayloads` receipt and each admitted digest/name route. Its current aliases use `paths` when present, or `path` alone. A replacement moves the previous alias to `historicalPaths` on the older route. Use `--retire-path OLD` for a removed path absent from HEAD. For a rename, also select the new path. A catalog-only retirement needs only `--catalog-output`.

3. Have the destination Worker use the approved catalog before transfer. If admission changes checkout HEAD, generate and check a fresh plan for that HEAD. Pass the approved plan and catalog to the uploader with one hidden stdin JSON line containing `planPath`, `catalogPath`, `token` and an ignored `statePath`. Leave the token out of files and command arguments.

4. If interrupted, resume with the same plan and state path. The uploader validates the whole plan before transfer, saves readback progress after each active group, and freshly reads back verified objects before reporting success.

## Git LFS delivery and recovery

- **Direct path** · Authorized exact OID, reviewed remote and executor authentication. Use `git lfs push --object-id origin <reviewed-oid>`. Keep sanitized auth/network/quota/integrity/permission results.
- **Completion** · Apply [upload acceptance](#upload-acceptance) to routine local uploads. For remote pointer delivery, verify size and SHA-256 from a fresh GitHub or empty-store download before merge. Retain authorized verified backups.
- **Fallback** · Only for unresolved technical failure with the same reviewed bytes and rights. Permission, quota, integrity and action denials require resolution at the owning boundary.

## Guarded CI fallback

| Outcome | Required evidence |
| --- | --- |
| Reviewed scope | Exact asset, source, privacy and licensing scope. One manifest-only PR adding `transport/manifests/<sha256-of-file>.json`. Corrected manifests use new hashes. |
| Guarded execution | [Main-only workflow](../.github/workflows/bounded-lfs-transport.yml) and [executor](tools/lfs_transport.py) own event, repository, ref, origin, format, size, count and schema bounds. Fetch and verify all sources before upload. After the manifest lands on main, an authorized operator starts the workflow manually with that exact manifest SHA. |
| Byte proof | Job fetches all uploaded or existing OIDs from GitHub. Independently repeat readback from another executor. |
| Separate pointer delivery | Current CI, branch rules and exact head. Guarded merge with `expected_head_sha` and applicable authorization for readiness and merge. |

```sh
python3.12 transport/tools/lfs_transport.py validate --manifest-sha256 "$manifest_sha256"
python3.12 transport/tools/lfs_transport.py readback --manifest-sha256 "$manifest_sha256"
```

- **Security** · Source and upload limits live in the executor. Extend allowlists or formats through code review. Preserve read-only ordinary PR CI and keep credentials, signed URLs and raw credential-bearing errors out of reports.
- **Review limits** · Transport proves byte identity. Asset quality, clinical/anatomical status, runtime, licensing and de-identification need independent evidence. [Historical executor recovery](../sources/recovery/completed-pilots/README.md).
