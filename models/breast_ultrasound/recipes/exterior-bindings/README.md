# Replay the breast and axilla exterior pilot

Use the repository's Python 3.12 and AssetKit with the ultrasound imaging dependencies. Field reproduction used NumPy 2.5.4, SciPy 1.18.1 and zlib 1.2.12. The input tours select exact exports through the registry. The breast and axilla declarations retain their source records, evidence hashes, attributions and recipes. The focused torso supplies the native HRA skin. The survey uses its existing regional supine profile to establish correspondences. Axilla uses samples along the authored arm rotation. Route-specific offsets preserve the independently reduced display surfaces, including the focused papillary closure and the survey aperture refinement. These fields reproduce the saved postures only.

From the repository root, choose a fresh scratch directory for each output. With the imaging environment activated, run the following.

```sh
recipe=models/breast_ultrasound/recipes/exterior-bindings
pilot=.artifacts/rgc-007-replay
python "$recipe/build.py" "$pilot/fields"
cmp "$recipe/bindings.json" "$pilot/fields/bindings.json"
env -u CODEX_THREAD_ID -u CODEX_SESSION_ID uv run python sites/anatomy-gallery/tools/bootstrap.py \
  --offline --exterior-pilot "$pilot/fields" --output "$pilot/gallery"
```

The [binding manifest](bindings.json) pins the native export, deformation field, decoded export and dimensions. The Gallery builder checks each replayed field against the tracked pin. The ordinary bootstrap supplies the rollback. The [runtime contract](../../../../packages/ultrasound-runtime/README.md#canonical-exterior-binding) describes identity, affine placement, crop and deformation.

To check geometry independently, set `BASE_PLAYER` to the baseline portable player. Decode with the browser module, replay the full contact surfaces at each supported pressure, then compare the plane intersections. The verifier checks triangle crossings across all parts on each saved plane. The portable player's media come from the verified playback packs.

```sh
node "$recipe/decode.mjs" "$BASE_PLAYER" "$pilot/fields" "$pilot/decoded"
PYTHONPATH=experiments/ultrasound-sweep python experiments/ultrasound-sweep/verify_breast_contact.py "$pilot/decoded"
PYTHONPATH=experiments/ultrasound-sweep python "$recipe/verify_cuts.py" "$BASE_PLAYER" "$pilot/decoded"
npm --prefix packages/ultrasound-runtime test
```

Build Workbench from the [recorded pilot manifest](../../../../records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md#local-pilot) into a separate output directory. With each local preview running, pass its player root to `node sites/anatomy-gallery/tools/verify_exterior_pilot.mjs URL`. Use Gallery's `/ultrasound-player/` and Workbench's root URL. The browser check seeks all 49 frames with the scan and section visible in turn, checks actual field requests, measures warmed scan and locator update cost, and exercises a missing field.
