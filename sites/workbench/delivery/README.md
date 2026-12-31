# Package Ultrasound Guides

## GitHub Pages from main

The [Pages workflow](../../../.github/workflows/pages.yml) builds on pull requests and publishes verified builds from `main` on push or manual dispatch. A merge to `main` releases the Pages UI. Review changes to teaching content before merging under the [promotion decision](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md). Gallery publication stays separate.

The [builder](pages.py) compiles Guides from the checked-out revision. It downloads the two Three.js modules and license in the [viewer lock](../../anatomy-gallery/viewer.lock.json) and verifies the bytes. Its only study inputs are the public inventory, `release.json`, packs and comparison media at the pinned [v1.0.1 data revision](../../../docs/ultrasound/release-v1.0.1.md#replay-and-rollback). The old HTML and JS never enter the build. The deploy job uses only this verified site and the `github-pages` environment restricted to `main`.

To reproduce the hosted build with the locked workspace and no private installation, run from the repository root in a full clone with tags. Use a fresh directory.

```sh
mkdir -p .artifacts
out=$(mktemp -d "$PWD/.artifacts/pages.XXXXXXXX")
mkdir "$out/public"
git archive pages-public-v1.0.1-9edc6537 inventory.json release.json packs media | tar -xf - -C "$out/public"
uv run --locked python -m sites.workbench.delivery.pages --public "$out/public" --out "$out/site"
node sites/workbench/delivery/rehearse.mjs "$out/site" guides
```

Use the [browser environment](../README.md#check-both-launchers) for the last command. Compare the printed inventory digest with the workflow log and the deployed `inventory.json`. Check both languages, a deep link and scan playback. Verify that the deployed inventory contains only Guides.

**Changing the study** · Generate a reviewed `selected` package below. Retain its public data under an immutable release reference. Update the workflow's input commit, the inventory SHA-256 in [pages.py](pages.py) and the applicable selection locks together in the promotion PR. Never upload the private installation to CI.

**Recovery** · Revert the affected source or data pin through a PR, then check the new deployment. Retry a failed deployment through the Pages workflow on the current main tip. The tag `pages-public-v1-3aec8ea5` preserves the complete previous standalone site for emergency recovery. If Actions itself is unavailable, restore a branch at that tag and select its root as the Pages publishing source with the matching environment permission.

## Local packaging

To start without an installation or release packs, [rebuild from the private source inputs](../README.md#rebuild-guides-from-source). That command also creates the selected candidate.

Build a static candidate from the [verified Guides installation](../guides/README.md#build-and-serve) with Node 24, Python 3.12 and the locked workspace. The [Pages and Gallery targets](../../../docs/ultrasound/README.md#delivery-strategy) share one set of relative files. The following commands only write local files. Use the reviewed selection for public builds.

## Build the release candidate

Use a fresh output directory. Save the printed release digest separately from the package, for example in the promotion PR.

```sh
out=.artifacts/guides-release
uv run --offline python -m sites.workbench.delivery --data .local/ultrasound/v1 \
  --out "$out" --media selected
node sites/workbench/delivery/verify.mjs "$out" --expect "$RELEASE_SHA256"
```

Set `RELEASE_SHA256` to the reviewed `releaseSha256` value before verification. This digest covers `inventory.json`, which binds the entry page, application, styles, viewer license, pack index, all packs and selected media. Verification rejects extra, missing, changed and linked files. Without an external digest the verifier can check internal consistency only. The data index `release.json` alone cannot identify the teaching text or player revision.

Only `selected` builds for ordinary static HTTPS hosting. It uses the [frozen route and image list](../../../docs/ultrasound/v1-reference-selection.json) and the [candidate lock](candidate-lock.json). The [learner projection](candidate.py) keeps standard sweeps, strips acquisition and review records, and copies only approved clinical originals and stamped illustration PNGs. Missing or altered inputs stop the build before the output directory appears. Review new hashes against the exact stop, teaching task, license, source conditioning and changes before updating the lock in a PR. An image that fails at playback falls back to Anatomy.

Serve the selected folder under a directory URL with a trailing slash. Outside loopback use HTTPS. The host must redirect the slashless path before HTML loads, preserving the query and letting the browser carry the fragment. For example, `/project/guides#late/0/1` must reach `/project/guides/#late/0/1`. The [Gallery Worker](../../anatomy-gallery/README.md#include-ultrasound-guides) supplies this mapping and keeps recovery identities. Check equivalent redirects on the actual Pages host before launch.

Rehearse locally using the browser checks below with this output as the input directory. The Guides check simulates a second HTTPS origin through loopback, checks credits and image failures and blocks external requests. Keep the release offline until approved.

## Private rehearsals

The following three profiles include review metadata. Even `none` must stay private. Serve on loopback only. The hostname guard cannot protect files copied to a host.

Choose fresh output paths. Each successful command prints a JSON size report in bytes. The output appears only after the browser decoder has reconstructed every member by SHA-256. Rebuild after changing the study selection, guide catalog, renderer or media.

```sh
data=.local/ultrasound/v1
out=.artifacts/guides-rehearsal
uv run python -m sites.workbench.delivery --data "$data" --out "$out/core"
uv run python -m sites.workbench.delivery --data "$data" --out "$out/full" \
  --media originals --reuse "$out/core"
uv run --with Pillow==12.2.0 python -m sites.workbench.delivery --data "$data" \
  --out "$out/display" --media illustration-webp --reuse "$out/full"
node sites/workbench/delivery/verify.mjs "$out/display"
```

| Profile | Comparison handling |
| --- | --- |
| `none` (default) | Tissue slice. No comparison image files or separate reference catalog inputs required. |
| `originals` | Verified clinical and AI images after the existing mismatch filter. Duplicate bytes share a path. |
| `illustration-webp` | Same clinical bytes. Re-encode AI PNGs at original dimensions with Pillow 12.2.0, libwebp 1.6.0, quality 88, method 6. Check the banner, small landmarks and enlarged comparison before selecting a derivative. |

To inspect one build manually, run `uv run python -m http.server 8876 --bind 127.0.0.1 --directory "$out/display"` and open [the player](http://127.0.0.1:8876/). Use a disposable browser profile. Verified compressed packs can persist in Cache Storage until eviction or profile removal. Stop the server with Ctrl-C.

## Measure and compare

Set the [browser test environment](../README.md#check-both-launchers). Each command starts and closes a loopback server under a nested project path and uses disposable Chrome profiles. Run timing checks without competing builds. For a different installation point `WORKBENCH_DATA` at its parent so the paired launcher opens the matching `v1` folder.

```sh
node sites/workbench/delivery/rehearse.mjs "$out/display" benchmark
node sites/workbench/delivery/rehearse.mjs "$out/display" throttled
node sites/workbench/delivery/rehearse.mjs "$out/display" guides
node sites/workbench/delivery/rehearse.mjs "$out/display" sweeps
```

- **Benchmark** runs five fresh contexts. It measures navigation or region selection through ready state and two animation frames. Count response bodies including the visible comparison after decode. The server disables HTTP caching and sends uncompressed JS. Check pack reuse on return and reload, motion without further requests, corrupt-pack rejection and retry. Heap readings are samples. Separate forced collections measure retained JS and backing storage, excluding GPU memory.
- **Throttled** measures three cold opens with Chrome emulating 10 Mbps and 80 ms latency. This is a controlled local scenario. Measure real routes separately.
- **Guides** runs the existing interface checks including missing-pack recovery, controls, comparison images, deep links and registered fetal sequences.
- **Sweeps** hashes the ordered scan canvas at every learner slider position for both static and Workbench builds. Compare the same browser and GPU. Guides can repeat stations or substitute named planes and excludes exploratory presets. Scanner station counts have a different scope.

### Compare player revisions

Keep a verified baseline directory and build the newer revision with the same study and media profile. Pass the new directory first.

```sh
node sites/workbench/delivery/rehearse.mjs "$out/display" compare "$previous"
```

The two builds must have identical pack indexes, including any candidate lock. An issue text change updates that lock even if scan packs match. Compare those builds separately. Their application receipts can differ. The harness alternates their order for six pairs of local opens and four pairs with the throttled settings. It checks the scan image, measures the first alternate phase separately if available and checks the first scan in every region. Each version also goes through a separate memory pass. Add Chrome's JS heap and backing storage after collection for retained bytes. These samples exclude GPU allocations, transient decode peaks and browser overhead.

## Reuse the SDK

[PackWriter](packs.py) accepts an explicit group of `Member` objects per `add_pack` call. The caller owns selection and grouping. Pass a previous output directory to reuse intact groups. A change to an XOR base invalidates dependent encodings. Every build verifies decoded bytes even on reuse. Use a fresh build without reuse when testing encoder changes.

[The Guides adapter](__main__.py) groups each region's base, shared meshes, details and patches. Extra variant meshes, individual volume differences, valve data and catalog data load separately. Scan motion stays local. Optional comparisons use digest-named static paths. [The reader](../../../packages/ultrasound-runtime/regional/packs.ts) accepts a manifest, expected digest and pack loader. The current loader requests whole packs, shares concurrent reads and validates cached bytes. Each member has its own compressed slice, original length and digest. The pack format version is independent of the regional study format.

The portable build compiles the two verified Three.js modules into one on-demand viewer chunk, carries the pinned license and the model notices from the retired player and loads the viewer alongside the catalog. The local Workbench still serves the original modules.

Guides owns the decoded fields for each mount. After WebGL texture upload it evicts the field promises and [releases their backing buffers](../../../packages/ultrasound-runtime/regional/upload.ts). Call `releaseUploaded` only after synchronous upload with exclusive ownership. Keep metadata, meshes and GPU textures for the active scan. Remounts reconstruct bytes from the verified packs. Scanner retains its own loader lifecycle. Optional phase data is matched to a detail ID and requested on first use.

For a new selection, change the owning study and its registration through the [promotion process](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md). Keep case names, counts and publication credentials out of the codec. Synthetic [offline tests](../../../tests/test_guides_delivery.py) exercise both languages without private data.
