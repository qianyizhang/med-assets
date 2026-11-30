# Asset storage and delivery

## Storage policy

| Owner | Role |
| --- | --- |
| Git | Package records, recipes, identifiers, evidence and provenance. |
| Git LFS | Active rebuild inputs and canonical working exports. |
| [R2 Object Library](#artifact-backups) | Approved public cold archives, source playback inputs and independent Gallery release recovery. |
| [Anatomy Gallery Site R2](#public-r2-downloads) | Immutable hash-addressed public assets, including documented delivery-only comparisons. |
| [Independent offline verification](../docs/BACKUP_CHECK.md) | Check a separately retained local tree or ZIP against an exact Git commit. |

### Git LFS lifecycle governance

Use Git LFS for active working sources and reviewed exports. Keep generated
ZIPs and cold bulk media in a pinned collection. Review consumers, recovery
and rights before moving a payload. [Retained asset check](../docs/WORKFLOW.md#retention)

`uv run python tools/verify.py offline` enforces
[the LFS policy](lfs-policy.json), including the ZIP restriction, 15 MiB cap
with path-specific exemptions, and stale-exemption checks. Verify hydrated
objects with `uv run python tools/verify.py payload-integrity`.
For authorized pointer delivery, push only the reviewed OID and verify a
fresh GitHub download against its size and SHA-256 before merge.

## Artifact backups

The [archive catalog](collection-archives.json) pins each Object Library ZIP
by key, size and SHA-256. Collections also pin member checksums, original
paths and attribution. Use approved private storage for restricted assets.
A fresh ZIP download and member-by-member restore establish recovery.

### Restore an archived collection

```sh
uv run python transport/tools/restore_collection.py hra-replay-sources
uv run python transport/tools/restore_collection.py teaching-media --subset dental-image26
```

Use `--from-zip PATH` for an offline restore and `--output DIRECTORY` for a
fresh target. The command verifies the ZIP and member identities and refuses
conflicting local bytes. For Gallery builds, restore both the
[standalone sweep packs](../experiments/ultrasound-sweep/gallery-discovery/README.md#restore-the-playback-packs)
and the [worked exam packs](../experiments/ultrasound-sweep/gallery-worked/README.md#restore-the-playback-packs).

### Gallery release recovery

Use [gallery_release.mjs](tools/gallery_release.mjs) with the release directory
and its pinned manifest SHA-256. The verified inventory lists exact Site
storage keys and independent recovery inputs. The Object Library backup
stores the exact manifest and pack files in one multipart archive below
`library/med-assets/gallery/`, including the built HTML needed by the offline preview.
Keep the server-assigned archive key, byte count and SHA-256 with the release
receipt. The manifest retains the framework and seed pins.

```sh
node transport/tools/gallery_release.mjs inventory "$RELEASE" --manifest-sha256 "$RELEASE_SHA256"
node transport/tools/gallery_release.mjs stage-plan "$RELEASE" --manifest-sha256 "$RELEASE_SHA256"
node transport/tools/gallery_release.mjs restore "$FRESH_RELEASE" --manifest-sha256 "$RELEASE_SHA256" --from "$VERIFIED_BACKUP"
```

`stage-plan` emits the verified transfer list and matching staging targets.
Use a newly authorized staging allowlist for these keys. Probe the required
objects first, reject conflicts in size or digest metadata, and transfer only
missing objects. The public-index uploader below retains its own write
admission. Use the independent backup inventory for Object Library. Keep the
completion receipt and matching integrity metadata for a clean upload. Verify a
fresh readback and offline playback after an interrupted upload or when the
release qualification calls for an independent restore. The earlier playback ZIPs
remain source-rebuild inputs.

Use the archive key and both hashes in the release receipt. Check the archive
hash before extracting into a fresh directory.

```sh
curl --fail --get --data-urlencode "key=$BACKUP_KEY" \
  https://r2-object-library.landy123007.chatgpt.site/download --output "$BACKUP_ARCHIVE"
printf '%s  %s\n' "$BACKUP_SHA256" "$BACKUP_ARCHIVE" | shasum -a 256 -c -
mkdir "$VERIFIED_BACKUP"
tar -xf "$BACKUP_ARCHIVE" -C "$VERIFIED_BACKUP"
node transport/tools/gallery_release.mjs verify "$VERIFIED_BACKUP" --manifest-sha256 "$RELEASE_SHA256"
```

Preview the verified release directly or use `restore --from` to install missing
or damaged packs atomically. [Run the loopback preview](../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player).

## Public R2 downloads

The [delivery index](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json)
declares Gallery routes at `/assets/<sha256>/<name>`. The
[Git-pinned fetcher](tools/fetch_asset.py) verifies exact bytes and rejects
redirects, changed encodings, corrupt cache entries and linked paths.

```sh
uv run python transport/tools/fetch_asset.py models/kidney_left/exports/metadata-cleanup-r01/kidney_left.glb --hydrate
```

Hydration requires a matching Git LFS pointer. For removed paths with a
verified Gallery copy, select the last tracked revision with `--commit`.
See the [FDI31 comparison](../reviews/swirendo_fdi31/2026-10-27-interface-locked/README.md#download-and-verification)
and [archived trachea projections](../reviews/trachea/2026-10-29-open-airway-r06/README.md#restore-the-exact-svgs-offline).

## Add or reverify R2 copies

### Upload acceptance

1. Use [the planner](tools/r2_migration.py) on the exact checkout and review
   path, rights, size, SHA-256, media type and the proposed index aliases.
2. Run [the uploader's read-only check](tools/r2_upload.mjs) with
   `--check <plan> <index>`. The bounded planner allows up to 32 paths and
   64 MB.
3. For an authorized upload, use the approved plan and catalog. Provide
   `planPath`, `catalogPath`, `token` and an ignored `statePath` as one hidden
   stdin JSON line. On failure, resolve the owning error before explicitly
   resuming. The uploader rechecks verified objects before success.
4. Check the live consumer and exact downloaded bytes before retiring the
   previous copy. Use [the Gallery recovery guide](../sites/anatomy-gallery/README.md#retention)
   for the maintained release and build artifacts.

The retired guarded LFS workflow and its 26 source manifests remain in
[the pinned historical tree](https://github.com/qianyizhang/med-assets/tree/849368b4d61be3d5cf08118bd369983b3ea7f4ed/transport/manifests).
