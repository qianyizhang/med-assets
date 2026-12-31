# Regional volume replay

Use [Workbench validation](../../../sites/workbench/validation/README.md) for the selected study, relationship checks and guide screens. These recipes reproduce earlier fields and scanner controls with their original inputs.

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

## Replay historical scanner evidence

Use the [capture, sealing and physics tools at `9956c632`](https://github.com/qianyizhang/med-assets/blob/9956c63275b2208006e4039cf2f4f6c3cb27bd29/experiments/ultrasound-sweep/volumetric/README.md#reproduce-the-registered-scans) in a separate checkout. Keep its package registry, viewer, recipes and private controls together. Later browser checks required the selected Guides digest even for a historical study. The paired verifier requires the combined or cardiac digest recorded at capture.

For a saved comparison, verify the issued v0.2 bundle, matching sealed study, stage inputs, private physics controls and browser pairs. Run the [full historical report](https://github.com/qianyizhang/med-assets/blob/9956c63275b2208006e4039cf2f4f6c3cb27bd29/experiments/ultrasound-sweep/volumetric/README.md#recompute-the-complete-physics-report). Use the cardiac flag only for the corresponding study and pairs. The [registered fit recipe](../../../models/pregnancy_mid_ultrasound/registered-fits.md#replay-the-surfaces) can regenerate four earlier short controls. Verify each against its original object hash and byte count before replay.

These checks apply to the recorded settings. For new work use the [paired launchers](../../../sites/workbench/README.md#check-both-launchers) and [regional benchmark](../../../docs/ultrasound/protocol-benchmark.md).

## Verify the three pregnancy stages

Use the [replay environment](#historical-regional-replay). Set `SEALED` to the verified historical combined study. Set `RECIPE` to the private regional recovery directory or a smaller copy prepared below. Use the issued v0.2 bundle as `BUNDLE`.

To prepare a smaller copy, set `RECOVERY` to the original private directory and choose an unused `RECIPE` path outside it. The [source reader](stage_sources.py) checks the original recipe and each required mesh before installing the copy.

```sh
run_volume_check "$V/stage_sources.py" "$RECOVERY" "$RECIPE"
```

Keep this directory private. The original `recipe.json` is retained byte for byte, including references to files outside the stage checks. The smaller copy supports stage checks and the historical physics report only. Keep the original recovery directory for other uses.

```sh
run_volume_check "$V/stage_checks.py" "$SEALED" "$BUNDLE" "$RECIPE"
```

The [source reader](stage_sources.py) restores the normal donors in maternal millimetres. The [stage check](stage_checks.py) verifies variant routing, native display meshes, the coarse label grids and the three fine fields. It tests the original and seated head sections, the abdominal cuts, cord attachments and nuchal protection. The source and seated head stacks each have 23 planes. The reported spans describe the synthetic geometry only.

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

Follow [historical replay](#replay-historical-scanner-evidence) for the corresponding capture and cardiac seal. Of the 116 presets, only the two outflow presets changed acquisition settings. They pivot at the original left outflow skin contact. The supplemental branches plane has no independent saved assessment. Keep original registration records for comparison and preserve the current teaching holds.

For a sealed v1 study use the [regional scanner](../../../sites/workbench/README.md#regional-scanner). Motion and local scan diagnostics require the upgraded v2 study.
