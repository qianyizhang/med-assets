# Body Systems

Use the ordinary [Anatomy Gallery preview](../../sites/anatomy-gallery/README.md#restore-and-build-locally) at `/#/use-cases/systems`. The [display index](display/index.json) owns the eleven systems, matched plate pairs and original source image hashes. The Gallery delivery index pins the exact WebP bytes. The [Body Systems use-case brief](../../docs/gallery/use-cases/body-systems.md) defines the learner journey and display requirements.

## Restore the media

The `teaching-media` archive contains 327 files at their issued repository-relative paths. Its [archive entry](../../transport/collection-archives.json) records the ZIP key and identity. The [member checksum list](backup-sha256.txt) preserves the exact entry names and hashes. Restore from a verified local ZIP with:

```sh
uv run python transport/tools/restore_collection.py teaching-media \
  --from-zip "$VERIFIED_TEACHING_MEDIA_ZIP"
```

Omit `--from-zip` to retrieve the pinned archive. Add `--output DIRECTORY` for a fresh verification tree. The restore rejects conflicting existing bytes before installing anything.

## Rebuild and verify the display

Use the [jobs](jobs.json) and [systems](systems.json) declarations, the restored teaching-media archive and the [Workshop build](../../assemblies/workshop-s1233/README.md#source-and-build). Seven native GLBs have exact AssetKit recipe pins. Twelve archived models have teaching-media member pins. The two s1233 Workshop GLBs have exact geometry byte pins. Ordinary Gallery assembly verifies the issued display independently of reconstructing the plates.

Fetch the exact native muscle and skeleton controls from their declared immutable Gallery routes before replay. The commands verify the Gallery delivery identity and populate the local delivery cache. The renderer and exporter keep the original input identities in their receipts.

```sh
uv run python transport/tools/fetch_asset.py --recovery models/muscle/exports/z-anatomy-r02/muscle_z_native_frame.glb
uv run python transport/tools/fetch_asset.py --recovery models/skeleton/exports/source-candidate-03/skeleton_source_frame.glb
```

Use the Workshop build's `replay` and `WORKSHOP` directories. The full lesson renders go in `renders`, and the optional two-scene Workshop preview goes in `workshop-preview`. For a new run, choose a new `replay` directory. Render with Blender 5.2.3. On macOS follow the repository's headless Blender approval instruction for the first run.

```sh
renders="$replay/renders"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P lessons/body-systems/render_gallery.py -- \
  --workshop "$WORKSHOP" --output "$renders"
uv run --with 'Pillow==13.0.0' python lessons/body-systems/export_gallery.py \
  --fresh-renders "$renders" --workshop "$WORKSHOP" \
  --output "$replay/display"
```

The exporter verifies the geometry bytes, ordered scene inputs, visible parts, camera pair and receipt hashes. The fresh PNGs may differ in metadata. Every decoded PNG must encode to the exact issued WebP. The output includes the original display index and reviewed stops, all reconstructed WebPs, and a separate `replay-evidence.json` with the new receipt and PNG identities. The [original replay bindings](display/replay-bindings.json) retain the original PNG, Workshop audit and render receipt pins.

If the exact original render and Workshop receipts and PNGs are available at their recorded paths, verify them without writing an export:

```sh
uv run python lessons/body-systems/export_gallery.py --check-replay-bindings
```

The lesson renderer accepts `--compare-regions --baseline "$renders" --output "$replay/region-comparison"` with the [active regional render definitions](regional-views.json). For the Workshop comparison pass `--workshop "$WORKSHOP" --compare-workshop "$refined/assemblies" --baseline "$renders" --output "$replay/workshop-comparison"`.

The [seven retired comparison definitions](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/lessons/body-systems/refinements) remain with the earlier lesson revision. The November 19 report and viewer can be recovered at Git revision `6f85d143`. The [published historical runner](https://github.com/qianyizhang/med-assets/tree/234652280d69b56e7e8f54cb0f982f980d21ccde/sites/body-systems-survey) is also available from the previous public checkpoint.

These recipe-evidence READMEs retain their exact reviewed text and original survey links. Use the restore command above for their media.

- [Adrenal study r05](../../assemblies/endocrine-locator/adrenal-study-r05/README.md)
- [Endocrine locator r02](../../assemblies/endocrine-locator/r02/README.md)
- [Terminal airspaces](../one-breath/terminal-airspaces/README.md)
- [Nail study r02](../../models/skin/nail-study-r02/README.md)
- [Skin teaching block r01](../../models/skin/teaching-block-r01/README.md)

## Related lesson actions

The optional 3D actions for Left vesical and Female context use the [pelvic layer config](../../sites/anatomy-gallery/app/src/content/gallery/pelvic-lesson-layers.json). Their [native export pins](pelvic-exports.json) follow the selected assessments, actual rendered-layer selectors and source frame. Use `assetkit impact` with the exact export key to trace the live and recipe uses.

The Reproductive left-pickup stop uses the [shared ovary lesson](../ovary-tubal-context/README.md) for pelvic orientation, enlarged HRA-derived views and the source comparison.
