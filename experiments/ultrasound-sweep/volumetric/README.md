# Regional volume replay

Use [Workbench validation](../../../sites/workbench/validation/README.md) for the selected study, relationship checks and guide screens. Use the [Guides source rebuild](../../../sites/workbench/README.md#rebuild-guides-from-source) to regenerate the current 116 captures and both players. The recipes below reproduce the earlier fields and scanner controls with their original inputs.

## Historical regional replay

For full replay, use the repository root, Python 3.12, a C compiler and the prepared scientific cache. Hydrate the pregnancy owners and source meshes for the stages you are checking with Git LFS. Set `BUNDLE` to the installed v0.2 bundle directory containing `manifest.json`. All checks read local inputs.

```sh
V=experiments/ultrasound-sweep/volumetric
export PYTHONPATH="$PWD:$PWD/$V"
export UV_CACHE_DIR="${US_SCIENTIFIC_CACHE:-$HOME/.cache/uv}"
run_volume_check() {
  uv run --offline --no-sync --with numpy==2.5.5 --with scipy==1.18.1 \
    --with scikit-image==0.26.0 --with trimesh==5.2.0 python -B "$@"
}
run_volume_check "$V/gestation.py" "$BUNDLE"
```

To check just the two owner exports without an installed bundle, use the same environment and hydrated owner meshes. Each command verifies the rebuilt bytes and prints the role and SHA-256. Run the full gestation check above to verify placement and field bytes as well.

```sh
run_volume_check models/pregnancy_first_normal_worked/spinal_echoes.py
run_volume_check models/pregnancy_late_ultrasound/maternal_bladder.py
```

The [raster tests](../../../sites/workbench/validation/test_raster.py) check axis order, the exterior boundary, triangle distance and invalid input rejection. The [gestation check](gestation.py) regenerates [spinal echoes](../../../models/pregnancy_first_normal_worked/spinal_echoes.py) and the [maternal bladder](../../../models/pregnancy_late_ultrasound/maternal_bladder.py). It verifies each registered export in scene units, checks the original placement in millimetres and requires each native field to reproduce the issued bytes before applying its replacement. It prints the new mesh, volume and metadata hashes without writing into the installation.

These are provisional comparisons. Keep the current teaching selections and measurement holds.

## Mid-pregnancy detail fields

Run `run_volume_check "$V/mid_pregnancy.py" "$BUNDLE"` in the same shell with the [trunk and thigh masters](../../../models/pregnancy_mid_ultrasound/trunk-fit.md) and [extended surface fits](../../../models/pregnancy_mid_ultrasound/registered-fits.md) hydrated. This prints hashes for the new display meshes and three compressed fields. It reads the issued region without modifying it.

The [grid sampler](detail_grid.py) uses a 0.15 mm thigh grid and 0.20 mm chest and pelvic grids. The [local tissue corrections](thigh_context.json) select 345 cells by index and prior material on the exact issued field. They affect only the thigh mask. Protected cells retain the issued background. The pelvic grid owns the shared boundary with the chest. The vessel selectors remain internal to the field.

This replay checks registration and material assignment. Measurements and teaching approval remain separate.

## Assemble the combined preview

Start in a clean checkout with the same environment and all three sets of registered surfaces hydrated. Set `PLAN` to the original opening plan and `INPUTS` to the local root containing the relative image paths in that plan. Keep the plan, 76 controls and installed volume private. The public source alone cannot reproduce them.

```sh
mkdir -p .artifacts
STUDY=$(mktemp -d "$PWD/.artifacts/regional.XXXXXXXX")
run_volume_check "$V/rebuild.py" --bundle "$BUNDLE" --plan "$PLAN" \
  --inputs "$INPUTS" --output "$STUDY/volume"
```

The [builder](rebuild.py) validates the issued bundle and opening controls, rebuilds the three changed regions and keeps the prior scans as controls. It installs a fresh directory only if the full pre-capture manifest matches the registered digest and every payload verifies. The manifest retains its original generator identity. The command prints the actual checkout revision separately.

The resulting volume has no new captures or assessments. It does not change the adopted installation.

## Reproduce the registered scans

For the combined v0.3 or articulated cardiac study, use the [read-only Workbench](../../../sites/workbench/README.md#regional-scanner) with the built viewer and the installed viewer inputs. In a second terminal, serve the pre-capture directory with the paths from the build.

```sh
sites/workbench/workbench scanner --no-open --study "$STUDY/volume"
```

In the build shell set `URL` to the printed loopback address. Use Chrome and Playwright as described in the Workbench instructions. The [browser check](../../../sites/workbench/tests/capture-volume.mjs) writes the saved acquisition for every preset. Stop the server after capture.

```sh
node sites/workbench/tests/capture-volume.mjs "$URL" "$STUDY/scans"
uv run --offline --no-sync --with numpy==2.5.5 --with scipy==1.18.1 \
  --with scikit-image==0.26.0 --with trimesh==5.2.0 --with pillow==13.0.0 \
  python -B "$V/seal.py" "$STUDY/volume" "$STUDY/scans" "$STUDY/sealed"
```

The [sealer](seal.py) checks the renderer, image membership, file hashes, decoded pixels and registered manifest. PNG encoding can vary by browser version. If a comparison fails, retain the private results for inspection. The sealed directory is a local replay. It adds no rulings and does not replace the installed baseline.

## Check the sealed scanner controls

Serve the sealed study with the [read-only Workbench](../../../sites/workbench/README.md#regional-scanner). Use its loopback address as `URL`. Set `CONTROLS` to the private physics directory containing `controls.json`, six compressed head stacks and `rv-targets.json`. Use a new path for `PAIRS`. Keep the generated images and measurements local.

```sh
node sites/workbench/tests/physics-controls.mjs "$URL" "$PAIRS"
uv run --offline --no-sync --with numpy==2.5.5 --with pillow==13.0.0 \
  python -B "$V/physics_controls.py" "$STUDY/sealed" "$PAIRS" "$CONTROLS"
```

The [browser check](../../../sites/workbench/tests/physics-controls.mjs) switches each patch off and back on and checks both repeated images. The [measurement check](physics_controls.py) verifies the sealed scan bindings, measures probe contact, compares the two inflow windows and tests head containment across 23 planes. The [mask projection](breast-masks.mjs) uses the registered patch and beam geometry for the breast and axillary comparisons. These are controls on synthetic images and geometry. They provide no new clinical assessment.

## Verify the three pregnancy stages

Use the same shell and `run_volume_check` function as above. Set `RECIPE` to the private regional recovery directory or a smaller copy prepared below. Use the issued v0.2 bundle as `BUNDLE` and the separate combined study as the first argument.

To prepare a smaller copy, set `RECOVERY` to the original private directory and choose an unused `RECIPE` path outside it. The [source reader](stage_sources.py) checks the original recipe and each required mesh before installing the copy.

```sh
run_volume_check "$V/stage_sources.py" "$RECOVERY" "$RECIPE"
```

Keep this directory private. The original `recipe.json` is retained byte for byte, including references to files outside the stage checks. The smaller copy supports these checks and the complete physics report only. Keep the original recovery directory for other uses.

```sh
run_volume_check "$V/stage_checks.py" "$STUDY/sealed" "$BUNDLE" "$RECIPE"
```

The [source reader](stage_sources.py) restores the normal donors in maternal millimetres. The [stage check](stage_checks.py) verifies variant routing, native display meshes, the coarse label grids and the three fine fields. It tests the original and seated head sections, the abdominal cuts, cord attachments and nuchal protection. The source and seated head stacks each have 23 planes. The reported spans describe the synthetic geometry only.

## Recompute the complete physics report

Use the same issued bundle, sealed study, recipe, private physics controls and freshly generated browser pairs as above. Run this from the repository root in the prepared scientific environment.

```sh
uv run --offline --no-sync --with numpy==2.5.5 --with scipy==1.18.1 \
  --with scikit-image==0.26.0 --with trimesh==5.2.0 --with pillow==13.0.0 \
  python -B "$V/verify_regional_physics.py" "$STUDY/sealed" --bundle "$BUNDLE" \
  --pairs "$PAIRS" --controls "$CONTROLS" --inputs "$RECIPE"
```

The [report command](verify_regional_physics.py) runs both sets of checks, verifies the renal and thyroid variants, and measures the carotid lumen, cranial structures, aortic shadow and superficial neck interfaces. It reads the aortic image directly from the verified study. It prints one JSON report on success. Keep the output local. No teaching decisions or installation files change.

Use the selected study’s saved presets for comparisons. Prior qualification decisions remain scoped to the original settings.

## Rebuild the articulated fetal heart

This separate draft uses the [owner recipe](../../../models/pregnancy_mid_ultrasound/cardiac-parts.md)
and [cardiac study registration](../../../packages/ultrasound-runtime/regional/cardiac.json).
Keep the frozen combined study as the comparison and use fresh directories.
With the scientific environment above, set `FROZEN` to the registered sealed
Candidate 2 directory. The cardiac builder checks its digest and the new
mesh bytes. The sealed study uses ejection valve positions. The optional
filling control contains the alternate chest field and four matching meshes. It reuses the unchanged background and detail grids, rasterizes
the revised heart at 0.20 mm and checks the final sampled connections.
The manifest retains the base generator lineage. Use the new digest to
identify the candidate. No images or rulings transfer from the frozen study.

```sh
STUDY=$(mktemp -d "$PWD/.artifacts/cardiac.XXXXXXXX")
run_volume_check "$V/cardiac_candidate.py" "$FROZEN" "$STUDY/volume"
run_volume_check "$V/cardiac_candidate.py" "$FROZEN" "$STUDY/filling" --filling-control
```

Use [the Workbench capture procedure](#reproduce-the-registered-scans)
against this new volume, from a clean checkout. Capture all 116 preset IDs. Only the two outflow presets use revised
acquisition settings. Both pivot at the original left outflow skin contact.
The left plane follows the ventricular apex, root and ascending aorta.
The right plane follows the pulmonary trunk toward its junction. The
supplemental branches plane cuts both pulmonary branches in the prototype.
It has no independent saved assessment. The original registration records
retain the source poses and landmarks for comparison. Use the active
preset pose, zoom window and console to reproduce the new images.
Append `--cardiac` to the seal command. To inspect the sealed study, serve
it with `scanner --no-open --study "$STUDY/sealed"`.
Open `#/volumetric?view=pregnancy-mid-normal--four-chamber` for the chamber
view or `#/volumetric?view=pregnancy-mid-normal--3vt` for the saved plane.
For sweep playback and local scan diagnostics, [upgrade the sealed cardiac
study](../../../sites/workbench/guides/README.md#build-and-serve) and serve
the resulting v2 directory with `--study`.

Use the [paired controls](#check-the-sealed-scanner-controls) and
[complete physics report](#recompute-the-complete-physics-report) against
the new sealed study. Pass `--cardiac` to `physics-controls.mjs`, `physics_controls.py` and `verify_regional_physics.py`. Without the flag these three commands select the combined v0.3 study. The physics report includes the paired checks. A pair from a different study must fail.

For [Workbench browser checks](../../../sites/workbench/README.md#check-both-launchers), pass the sealed cardiac directory as the positional argument to `prepared.mjs`. Its saved-scan check uses `probe-sweep.mjs --sealed`. The regular sweep and fidelity checks use the selected v2 study.
