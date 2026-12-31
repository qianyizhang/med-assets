# Asset storage and delivery

## Storage policy

Choose [what needs to survive review](../docs/WORKFLOW.md#retention) first.
See the [glossary](../GLOSSARY.md) for storage terms.

| Material | Destination | Authority | Procedure |
| --- | --- | --- | --- |
| Package records, recipes, identifiers, evidence and provenance | Git | GitHub push | [Independent tree or ZIP verification](#offline-backup-verification) |
| Frequently edited sources & reviewed working exports (`< 15 MiB` or exempted) | **Git / Git LFS** | GitHub push | [Git LFS lifecycle governance](#git-lfs-lifecycle-governance) |
| On-demand editable sources, cold bulk inputs & playback ZIPs (`collection-archives.json`) | **Object Library** | `OBJECT_LIBRARY_UPLOAD_PASSWORD` | [Artifact backups](#artifact-backups) |
| New or updated Gallery release packs (`assets/sha256/<pack-sha256>`) | **Gallery Site R2** | Authorized Gallery staging allowlist | [Gallery release recovery](#gallery-release-recovery) |
| Public-index `/assets/<sha256>/<name>` writes (`delivery-index.json`) | **Gallery Site R2** | Gallery owner session or upload token | [Upload acceptance](#upload-acceptance) |
| Independent offline snapshot of a Gallery release (manifest + packs + offline HTML) | **Object Library** (`library/med-assets/gallery/`) | `OBJECT_LIBRARY_UPLOAD_PASSWORD` | [Gallery release recovery](#gallery-release-recovery) |
| Selected public files for an authorized GitHub Pages mirror | **Object Library** staging → **Vercel Blob** | Object Library upload credential | [Public distribution mirror](#public-distribution-mirror) |
| Private, restricted or `localOnly` media (e.g., Image 2.6 films, retired dental originals) | **Local Recovery Cache** or approved private storage only | Never upload to Object Library or Gallery Site R2 | [Archive media](../sites/anatomy-gallery/README.md#archive-media) |

### Credentials and `.env.local`

- **Check `.env.local` first for Object Library uploads.** Read `OBJECT_LIBRARY_UPLOAD_PASSWORD` from the ignored repository-root `.env.local` (or the current process environment) before asking the user. Pass it only via stdin or request header (`x-upload-password`), with shell tracing off (`set +x`) and verbose output disabled; keep secrets out of argv, shell history, logs and Git. Ask the user only when `.env.local` does not define it or the endpoint rejects it with `403`.
- **Keep destination and action credentials separate.** Object Library and Gallery Site R2 are separate Sites with separate buckets and credentials:
  - Send `OBJECT_LIBRARY_UPLOAD_PASSWORD` only to **Object Library** for uploads and explicit mirror publication. It cannot delete objects or authorize **Gallery Site R2** writes. Keep it out of Pages and Blob requests.
  - **Object Library deletion** requires its separate owner-generated **Delete API key** (issued once under `/setup` → Owner settings) or the owner UI Delete action.
  - **Gallery Site R2 writes and deletions** require Gallery owner authorization, a Gallery upload token, or a freshly authorized Gallery staging allowlist.

### Public distribution mirror

For an approved optional mirror, follow the **Public distribution** procedure
in the shared `r2-object-backup` skill and the
[Object Library API guide](https://r2-object-library.landy123007.chatgpt.site/api-guide.md).
Use the canonical Site host in that link. Stage only selected, licensed public
exports under `mirror/med-assets/<release>`. Exclude patient data, private
inputs, recovery archives and local-only media. Preserve original licenses,
paths and digests. Keep the returned R2 keys, publication manifest and verified
receipt with the release. Object Library R2 remains authoritative for these
staged files. The temporary Hong Kong Blob copy provides delivery only.

Check the consuming page against the receipt URLs with the original host
blocked. Require correct media types, cross-origin reads, matching bytes and
successful rendering. Keep existing routes until deployment is authorized
separately. Mirror publication leaves Gallery Site R2, the delivery index
and the backup catalog unchanged. Check all active readers before proposing
any separate, exact-key cleanup.

The [December 2026 Echo Atlas trial](https://github.com/qianyizhang/med-assets/blob/27612d5e/transport/mirror-trials/echo-atlas-20261224.json)
verified two simulated images with a temporary browser override. The later
[48-image demonstration](https://github.com/qianyizhang/med-assets/tree/733675fec442babbd86b814be8fd6b105afc9780)
tested range delivery. Neither established mainland reachability or interactive
volume performance. The regional [Guides](../docs/ultrasound/README.md#delivery-strategy)
replace the frame demo on Pages. Its original objects remain outside this retirement.

### Git LFS lifecycle governance

Review consumers, recovery and rights before moving a payload. Keep disposable build ZIPs in scratch.

`uv run python tools/verify.py offline` enforces
[the LFS policy](lfs-policy.json), including the ZIP restriction, 15 MiB cap
with path-specific exemptions, and stale-exemption checks. Verify hydrated
objects with `uv run python tools/verify.py payload-integrity`.
For authorized pointer delivery, push only the reviewed OID and verify a
fresh GitHub download against its size and SHA-256 before merge.

### Editable Blender sources

Restore only the scenes needed for editing or replay. A full Gallery build needs
all four and the [on-demand models](#on-demand-gallery-revisions). Save edits in
a new revision. [Collection restore](#restore-an-archived-collection) reuses matching
files and refuses conflicting bytes or linked paths.

| Collection | Original file | Use |
| --- | --- | --- |
| `imported-blender-sources-01` | `body/anatomy-workshop-r1/Anatomy_Workshop.blend` | Workshop editing and compact recipe |
| `imported-blender-sources-02` | `body/breathing/Breathing_Assembly.blend` | Breathing source and dome motion replay |
| `imported-blender-sources-03` | `heart/Cardiac_Atlas/Cardiac_Atlas.blend` | Static atlas and great vessels |
| `imported-blender-sources-04` | `heart/Cardiac_Atlas_Animated/Cardiac_Atlas_Animated_Source.blend` | Editable cardiac rig and shared-source exports |

```sh
for suffix in 01 02 03 04; do
  uv run python transport/tools/restore_collection.py "imported-blender-sources-$suffix" || break
done
```

For loose baked textures, hydrate the donor GLBs and run `uv run python tools/restore_textures.py workshop`
or `uv run python tools/restore_textures.py cardiac`. Restore keeps the original relative paths and
the [original import identities](../docs/WORKFLOW.md#import-and-source-integrity).
Gallery continues to serve the same hash-addressed downloads.

### UV layouts

The 17 Workshop diagrams and one static Cardiac Atlas diagram are optional
drawings of existing polygon UVs. Editing and rendering use the UVs in the
meshes directly. The historical cardiac texture plate and ZIP used the cardiac PNG at `3ab8a616`.

Use Blender 5.2.3 with its Python 3.13 ABI. Install Pillow in scratch once.
Run the command for the desired package from the repository root. The Workshop
uses its hydrated compact scene. The cardiac replay uses the [restored static atlas](#editable-blender-sources).

```sh
uv pip install --target .artifacts/uv-pillow --python-version 3.13 --only-binary :all: Pillow==12.2.0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python tools/restore_uv_layouts.py -- workshop .artifacts/uv-pillow

uv run python transport/tools/restore_collection.py imported-blender-sources-03
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python tools/restore_uv_layouts.py -- cardiac .artifacts/uv-pillow
```

[Replay](../tools/restore_uv_layouts.py) checks every PNG against the original
import checksum before installing any of that package's layouts under `textures/`.
It refuses conflicting files. No unwrap or texture bake is needed.

### On-demand Gallery revisions

The [Gallery admission ledger](../sites/anatomy-gallery/library-admission.json)
names the recovery collection for each archived historical or replay-only GLB.
Restore the relevant collection before running a recipe. Restore all five
before a full Gallery build on a fresh checkout. These files return to their
original, ignored paths. The public model URLs and download identities stay fixed.

```sh
for suffix in 01 02 03 04 05; do
  uv run python transport/tools/restore_collection.py "gallery-replay-and-wave5a-$suffix" || break
done
```

[AssetKit](../experiments/ultrasound-sweep/development/README.md#restore-the-reviewed-figures)
reads restored review figures from its local cache. The offline metadata gate checks pinned member
manifests without fetching or installing these payloads.

## Offline backup verification

Use Git 2.45+ and the [read-only checker](tools/backup_check.py) from the repository root. Compare a full commit ID to a stable tree or ZIP with repository-relative paths. Keep reports private.

```sh
commit=$(git rev-parse HEAD)
uv run python transport/tools/backup_check.py --commit "$commit" --inventory
uv run python transport/tools/backup_check.py --commit "$commit" --backup-tree /path/to/tree
uv run python transport/tools/backup_check.py --commit "$commit" --backup-zip /path/to/backup.zip
```

Inventory lists expected identities and sizes. For either backup check require exit 0 and `completeCurrentTree`. Exit 1 indicates gaps, including unresolved LFS pointers. Exit 2 indicates invalid input or a check error. See [failure cases](../tests/test_backup_check.py). Coverage excludes ignored files, other commits and remote availability. [Original import checksums](../docs/WORKFLOW.md#import-and-source-integrity) cover the earlier archives.

## Artifact backups

The [archive catalog](collection-archives.json) pins each Object Library ZIP
by key, size and SHA-256. Collections also pin member checksums, original
paths and attribution. Use approved private storage for restricted assets.
A fresh ZIP download and member-by-member restore establish recovery.

### Private recovery

Keep private archives off public storage. Record each original path, revision, digest and restore command in the local receipt. For a container holding multiple packages, pin its digest separately. Extract to fresh private storage and check each package against its original digest. Run the matching reader for each package. For workspace snapshots, compare the restored path set, modes and file hashes. Keep the originals on any mismatch.

[Workbench](../sites/workbench/README.md#prepare-a-guided-study) owns the study restore. The ignored recovery cache keeps migration instructions alongside the archived workspaces. Copies on one disk still need an independent backup for protection against disk loss.

### Plan and verify a new collection

Run the [collection planner](tools/archive_collection.py) from the repository
root with exact, hydrated paths and public rights evidence for the selected
bytes and names.

```sh
uv run python transport/tools/archive_collection.py plan --collection "$COLLECTION" \
  --paths-file "$PATH_LIST" --rights-evidence "path:$PUBLIC_RIGHTS_RECORD"
```

Use a JSON path array, one repository-relative path per line, or repeated
`--path` arguments. A rights record can be a repository-relative file or
a short public attestation supplied with `note:`. The plan checks the selected
files against Git HEAD and the index. It rejects restricted and local-only content.
A direct backup may include an imported LFS source only if its hydrated bytes match
the immutable import checksum and the public Gallery declaration at the original path.
The import ledger and delivery controls must match HEAD. Imported files cannot enter
the deferred backup stage. For a collection move, complete public approval,
upload, fresh recovery and reader migration before untracking the original.
Pin the byte count, SHA-256 and verified collection member in the owning
package's source and export records.

Review `.artifacts/r2-backup-plans/<collection>/plan.md` with its matching
`plan.json`. Version 2 stores readers once under `retainedReport`. It lists
only new catalog entries under `proposedCatalogEntries` and pins every ZIP,
source and rights record. Regenerate old plans against the current checkout
and obtain approval of the new hash before applying them.

Each ZIP is at most 32 MiB, including its metadata.
A member too large to store as-is is tested as a separate compressed ZIP.

Record approval of the exact plan hash before running the `apply` command
shown in `plan.md`. Apply checks for drift and rebuilds the ZIPs locally before
contacting Object Library. It skips matching remote objects, verifies anonymous
readback and restores every member into a fresh directory before updating the
archive catalog and writing apply receipts. New catalog entries also pin a
tracked copy of the exact ZIP member manifest in `transport/collection-members/`.
When a selected ultrasound review image matches its package's committed
`evidenceSha256`, the planner groups it with other bound images and records
the `ultrasound-review` role in the plan and catalog. AssetKit uses that
role to locate images named by current reviews. An archive member alone
never creates a preview. General recovery files stay in separate chunks.

AssetKit verifies historical source recovery against exact member identities. The legacy teaching-media collection pins the [Body Systems member checksum list](../lessons/body-systems/backup-sha256.txt) and names public recovery sources in `recoveryMemberBytes`. Its `mediaBytes` entries retain the private film restriction after Gallery playback retirement.

A resumable failure leaves the tracked sources in place. Reuse the same reviewed plan after the reported
provider wait or after resolving the failure. Retirement is a separate change
that also verifies any migrated readers.

### Stage retired Git LFS payloads for a later collection

Check each reader and document public redistribution rights before removing a
file. Stage the hydrated original while it still matches both HEAD and the
index. Use repeated `--path` flags or `--paths-file` with an exact inventory.

```sh
uv run python transport/tools/stage_backup.py add --batch "$BATCH" \
  --reason "$REASON" --rights-evidence "path:$PUBLIC_RIGHTS_RECORD" \
  --paths-file "$PATH_LIST"
uv run python transport/tools/stage_backup.py verify --blobs
uv run python transport/tools/stage_backup.py list
```

The [tracked ledger](backup-stage.json) records each original path, source
commit, rights evidence and whether the exact payload had a public Gallery
delivery entry when staged. Keep the ignored
`.local/recovery/backup-stage/blobs/` directory available through closeout.
Multiple original paths can share one local blob, and a digest can appear in
both Gallery and non-Gallery subtotals. The offline gate checks ledger
metadata in a clean checkout. The payload-integrity gate requires every local
staged blob. Private, restricted and local-only payloads retain their private
storage rules.

After committing the removals and ledger, create the consolidated plan. Planning and apply require the entire ledger in the working tree and Git index to match the closeout commit.

```sh
uv run python transport/tools/stage_backup.py plan-flush --collection "$COLLECTION"
```

Review the original path and rights of each member in the plan. The plan hash
covers closeout HEAD and the exact staging ledger. After approval of that
hash, run the `archive_collection.py apply` command from the plan.

Planning and apply check historical pointers, local blobs and rights at both
HEAD and each source commit. For commits before the organ review ledger was
renamed, the planner checks the original record. Missing or ambiguous records
block the operation. Apply reads the archive back anonymously and restores
every original path to a fresh directory. It writes
the verified catalog, member manifests and receipt before clearing the ledger.
If apply is interrupted before the ledger clears, keep the staged bytes and
retry the same approved plan once the failure is resolved.

### Restore an archived collection

```sh
uv run python transport/tools/restore_collection.py hra-replay-sources
uv run python transport/tools/restore_collection.py teaching-media --subset dental-image26 \
  --from-zip .artifacts/recovery-cache/med-assets-teaching-c803735.zip --output "$FRESH_PRIVATE_DIRECTORY"
```

Use `--from-zip PATH` for an offline restore and `--output DIRECTORY` for a
fresh target. The command verifies the ZIP and member identities and refuses
conflicting local bytes. For Gallery builds, follow the pack-specific recovery
instructions for the
[standalone sweep packs](../experiments/ultrasound-sweep/gallery-discovery/README.md#restore-the-playback-packs)
and the [worked exam packs](../experiments/ultrasound-sweep/gallery-worked/README.md#restore-the-playback-packs).

### Gallery release recovery

For Gallery 0.5.2 use the [build 24 source and manifest](../sites/anatomy-gallery/README.md#reproduce-gallery-052-build-24). The integrated review correction gives a different manifest.

Use [gallery_release.mjs](tools/gallery_release.mjs) with the built release and its
manifest SHA-256. For routine releases, verify the live Site and fix any regressions
in a new build. If independent offline recovery is required, use an approved
Object Library backup of the manifest, packs and offline HTML under
`library/med-assets/gallery/`. Record its key, size and hash in the receipt.

```sh
node transport/tools/gallery_release.mjs inventory "$RELEASE" --manifest-sha256 "$RELEASE_SHA256"
node transport/tools/gallery_release.mjs stage-plan "$RELEASE" --manifest-sha256 "$RELEASE_SHA256"
```

Use a newly authorized Gallery staging allowlist for those exact targets.
Probe first, reject size or digest conflicts and transfer only missing objects.
[Public index uploads](#upload-acceptance) have separate admission.
Keep the receipt and integrity metadata. Verify fresh readback and offline
playback after interruption or when required for qualification. Retain the
original playback ZIPs for source rebuilds.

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

For Gallery 0.4.1 (build 20), resolve the fields below in the [build 20 receipt](https://github.com/qianyizhang/med-assets/blob/34bb68dce5d63eaa49a29d28b12cd469ad1ce1b0/sites/anatomy-gallery/snapshot-reference.json#L45-L88). First restore `guidesV10Publication.backupArchive`
as above using the build 18 manifest hash. Keep that directory intact. Download
`livePublication.deltaArchive` with the same download and SHA-256 checks.
It contains the new manifest and 13 new Guides packs. Set `DELTA_ARCHIVE` to
the verified patch file, `PATCHED_RELEASE` to a fresh directory and
`RELEASE_SHA256` to `livePublication.manifestSha256`.

```sh
mkdir "$PATCHED_RELEASE"
tar -xf "$DELTA_ARCHIVE" -C "$PATCHED_RELEASE"
python3.12 - "$VERIFIED_BACKUP" "$PATCHED_RELEASE" "$RELEASE_SHA256" <<'PY'
import hashlib, json, shutil, sys
from pathlib import Path

base, target = map(Path, sys.argv[1:3])
raw = (target / "manifest.json").read_bytes()
if hashlib.sha256(raw).hexdigest() != sys.argv[3]:
    raise SystemExit("Unexpected patch manifest")
for digest in json.loads(raw)["packs"]:
    path = Path("packs/assets/sha256") / digest
    if not (target / path).exists():
        shutil.copyfile(base / path, target / path)
PY
node transport/tools/gallery_release.mjs verify "$PATCHED_RELEASE" --manifest-sha256 "$RELEASE_SHA256"
```

For a documentation build with a `recoveryBase` in the
[publication record](../sites/anatomy-gallery/snapshot-reference.json), use the
base publication's `backupArchive` and verify the extracted release against
the base `manifestSha256` first. Set `CHANGELOG_PATH` to the Markdown from the
target build and `RELEASE_SHA256` to the target manifest hash. Recover
`sites/anatomy-gallery/changelog.md` from repository commit `56dcc049` for
Site build 16 or `c6ac3af` for Site build 15.

```sh
node --input-type=module - "$VERIFIED_BACKUP/manifest.json" "$CHANGELOG_PATH" "$RELEASE_SHA256" <<'JS'
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
const [path, changelogPath, expected] = process.argv.slice(2);
const manifest = JSON.parse(await readFile(path, 'utf8'));
manifest.changelog = await readFile(changelogPath, 'utf8');
const restored = JSON.stringify(manifest) + '\n';
if (createHash('sha256').update(restored).digest('hex') !== expected) {
  throw new Error('Restored manifest differs from the target release pin.');
}
await writeFile(path, restored);
JS
node transport/tools/gallery_release.mjs verify "$VERIFIED_BACKUP" --manifest-sha256 "$RELEASE_SHA256"
```

[Preview](../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player)
the verified release directly. To install a fresh copy or atomically repair
missing or corrupt packs, run the following command. It verifies the manifest
and each member slice and can resume after interruption.

```sh
node transport/tools/gallery_release.mjs restore "$RELEASE" --manifest-sha256 "$RELEASE_SHA256" --from "$VERIFIED_BACKUP"
```

## Public R2 downloads

The [delivery index](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json)
declares Gallery routes at `/assets/<sha256>/<name>`. The
[Git-pinned fetcher](tools/fetch_asset.py) verifies exact bytes and rejects
redirects, changed encodings, corrupt cache entries and linked paths.

```sh
uv run python transport/tools/fetch_asset.py \
  models/kidney_left/exports/metadata-cleanup-r01/kidney_left.glb \
  --commit 3c811a17d7a2284e37da01e73caad4ccff1d705f \
  --cache-dir sites/anatomy-gallery/.local/recovery/delivery
```

For a package export with a declared `GalleryRecovery`, use `--recovery` with the export path under its current package. The fetcher resolves the declared immutable route by SHA-256 and issued filename, checks its size and public status, and installs the verified bytes in the Gallery delivery cache. Replay reads the cache without recreating the original tracked path. [Body Systems examples](../lessons/body-systems/README.md#rebuild-and-verify-the-display)

For other removed paths with a verified Gallery copy, select the last tracked
revision with `--commit` to restore into the cache while its URL is served.
Use `--hydrate` for a matching Git LFS pointer. For Cardiac Atlas JSON,
`--hydrate` verifies and expands the tracked gzip source locally. The
[Atlas recovery command](../heart/Cardiac_Atlas/geometry_inputs.py) restores both geometry files.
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

## Retiring and deleting stored objects

Object Library (`r2-object-library.landy123007.chatgpt.site`) and Gallery Site R2
(`med-assets-model-survey.landy123007.chatgpt.site`) are independent Sites with separate
buckets, APIs and credentials. Never apply Object Library's Delete button, API or secret
key to Gallery Site R2, or pass a raw SHA-256 in place of an exact storage key.

### Object Library deletion

Reference: [Object Library API guide](https://r2-object-library.landy123007.chatgpt.site/api-guide.md).
Deletion is permanent, operates on one exact opaque key at a time, and requires a separate
owner-generated **Delete API key** (or the owner UI Delete action); `OBJECT_LIBRARY_UPLOAD_PASSWORD`
cannot delete objects.

1. Inventory the exact opaque key from the listing (`library/...`), check
   [collection-archives.json](collection-archives.json), release receipts and downstream
   consumers, confirm an independent copy or approved retirement, and obtain explicit user
   approval on the exact key(s).
2. With shell tracing off (`set +x`) and verbose output disabled, pass the Delete API key
   through stdin (`Authorization: Bearer <DELETE_SK>`) to delete one exact key:

   ```bash
   set +x
   BASE='https://r2-object-library.landy123007.chatgpt.site'
   KEY='library/path/exact-key-from-listing'
   read -rs -p 'Delete API key: ' DELETE_SK; printf '\n'
   printf 'Authorization: Bearer %s\n' "$DELETE_SK" | curl --silent --show-error \
     --header @- --request DELETE --get --data-urlencode "key=$KEY" \
     --write-out '\nHTTP %{http_code}\n' "$BASE/api/objects"
   unset DELETE_SK
   curl --silent --show-error --head --get --data-urlencode "key=$KEY" "$BASE/download"
   ```

3. Expect `DELETE` **204** (`404` means already absent), then confirm `HEAD /download?key=...`
   returns **404** and the key is absent from the parent listing. On network uncertainty,
   check `HEAD` and the listing before retrying.

### Gallery Site R2 retirement and deletion

Applies only to Anatomy Gallery (`med-assets-model-survey.landy123007.chatgpt.site`).
Do not touch Object Library during Gallery retirement.

1. **Resolve exact keys.** Start from this guide, the [delivery index](../sites/anatomy-gallery/app/src/content/assets/delivery-index.json),
   the active release manifest, and the deployed Gallery Worker's asset lookup
   ([asset-delivery.js](../sites/anatomy-gallery/app/src/content/shared/asset-delivery.js),
   [release-delivery.js](../sites/anatomy-gallery/app/src/content/shared/release-delivery.js)).
   Resolve each supplied SHA-256 or URL to its exact Gallery Site R2 key (`assets/sha256/<sha256>`
   or pack key). Never infer the key from the public URL. If no candidates were supplied, ask
   the user for them.
2. **Dry-run and approval.** For each candidate key, report its SHA-256 and byte size, every
   alias or consumer still referencing it, and where a verified recovery copy lives. Check
   Ultrasound Anatomy, Body Systems, restore manifests, release packs and
   `uv run python tools/verify.py retained PATH` for each corresponding [repository path](../docs/WORKFLOW.md#retention). Skip anything still in use, shared with a
   retained asset or pack, or lacking a verified recovery copy. Obtain explicit user approval
   on the exact remaining keys before permanent deletion.
3. **Unlist, verify, then exact-key delete.** After approval, remove obsolete Gallery
   references first and verify that retained consumers still work. Delete only the approved
   keys through an existing authorized Gallery operation. If none exists, stop, report the
   blocker and propose a Gallery-only, owner-authenticated exact-key operation; test any new
   operation on a disposable object before using it on real assets. Never use wildcard,
   prefix or bucket deletion.
4. **Verify and report.** Confirm each deleted key is absent from Gallery Site R2, its old
   URL no longer serves the object, and a retained neighboring asset still serves cleanly.
   Report the exact keys deleted, checks passed, and anything skipped or only unlisted.

The retired guarded LFS workflow and its 26 source manifests remain in
[the pinned historical tree](https://github.com/qianyizhang/med-assets/tree/849368b4d61be3d5cf08118bd369983b3ea7f4ed/transport/manifests).
