# Regional volume replay

For new work, start with the [registered regional study](../../../sites/workbench/README.md#prepare-a-guided-study). The occupancy audit below reads that study. The older reconstruction and physics checks use their own historical inputs.

## Inspect the current study

Build a private, report-only [assembly audit](audit_occupancy.py). It reads the selected `study/` and `filling/` in place. It needs the [prepared checkout](../../../README.md#local-checkout), Node 24, a C11 compiler and the three scientific wheels below. Use a fresh directory outside the installed data. With a populated cache, add `--offline` to the install command.

```sh
V=experiments/ultrasound-sweep/volumetric
mkdir -p .artifacts
AUDIT=$(mktemp -d "$PWD/.artifacts/occupancy.XXXXXXXX")
uv pip install --python .venv/bin/python --target "$AUDIT/science" --no-deps \
  scipy==1.18.1 trimesh==5.2.0 manifold3d==3.3.2
run_occupancy() {
  PYTHONPATH="$PWD:$PWD/src:$PWD/$V:$AUDIT/science" uv run --offline --no-sync python -B "$@"
}
run_occupancy "$V/test_assembly_audit.py"
run_occupancy "$V/audit_occupancy.py" "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1" "$AUDIT/report"
run_occupancy "$V/test_assembly_audit.py" --report "$AUDIT/report/audit.json"
```

Open `report/index.html` for the nine regions. Inspect a pair or part for the cropped model section, native sampling, materials, saved positions and source hashes. `audit.json` contains measurements, controls and locations. `exposure.csv` includes other acquisitions sharing each measured pair, including those with zero sampled hits. Keep all three files private. The final command checks the [registered examples](../../../records/campaigns/ultrasound-occupancy.md) and is deliberately separate from the release gates.

The [AssetKit readers](../../../src/assetkit/README.md#check-a-registered-assembly) work without a scanner. The [regional adapter](occupancy_fields.py) selects each variant and lesion separately, samples detail and lesion material IDs at native cell centers and uses the [beam screen](occupancy-rays.mjs) to estimate exposure. The [diagnostic sections](occupancy_sections.py) distinguish exact intersections from occupancy of the base grid. The main example in each region adds an independent raster comparison and a zero-thickness trace across its saved sweep. These measurements cannot establish what a learner identifies on grayscale. The [approved relationships](../../../records/campaigns/ultrasound-relationship-repairs.md#which-relationships-count) now govern a separate private comparison.

### Inspect adult heart connections

For the [adult heart investigation](../../../records/campaigns/ultrasound-heart-rebuild/baseline.md#what-the-source-connects), run these after the setup above. This report reads the selected study and leaves the relationship gate unchanged.

```sh
run_occupancy "$V/test_inspect_heart_paths.py"
run_occupancy "$V/inspect_heart_paths.py" "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1/study" > "$AUDIT/paths.json"
```

Each pair has a source intersection, shared grid centers and the count still labeled as blood. The [reader](inspect_heart_paths.py) picks a deep, uniquely assigned blood cell in each space and checks connectivity through blood cells belonging only to that pair. Read `faces` separately from `including_diagonals`. A null passage lacks an exclusive seed. A disconnected pair of seeds can miss a contact elsewhere. Inspect the interface and all components before drawing conclusions about a wall, valve or vessel.

## Compare a private repair

Use the setup and registered report from [Inspect the current study](#inspect-the-current-study). The [comparison](relationship_gate.py) runs separately from the report-only screen and the public release checks. Never overwrite the control, an earlier output or the [frozen ledger](../../../records/campaigns/ultrasound-relationship-v1.0.1.json) during a trial.

```sh
CONTROL="${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1"
run_occupancy "$V/test_relationship_sites.py"
run_occupancy "$V/relationship_gate.py" "$CONTROL" "$AUDIT/report/audit.json" "$AUDIT/baselines"
```

The control should report 67 checks, two open groups and zero regressions. A clean replay earns no repair credit. The [routine CI tests](../../../tests/test_relationship_gate.py) use synthetic measurements without private data.

- `baseline.csv` lists the per-case checks, violations and dependent acquisition IDs. `sharedCells` and `pairSamplePositions` include the whole pair, even a legitimate join. Read `violationCells` and `violationMm3` for the forbidden portion.
- `contacts.csv` lists every measured contact by case. The zero-based `pair` column opens `report/index.html#<region>/contact/<pair>`. `sampling.csv` compares source components with groups connected through faces or through any neighboring cells. Counts can miss identity loss. Both CSVs describe the control.
- `decision.json` records the input hashes, raw per-case comparisons, changed regions, required views, review keys and results. Compare exact source measurements before rounding. On a changed grid, sample both operands on each lattice. Never compare counts taken at different pitches.

Freeze the [trial plan](../../../docs/ultrasound/experiment-template.md) before collecting evidence. Set `TRIAL` to a separate complete regional `v1` or `study` directory. A study alone uses the registered filling control. A v1 package must include that same filling payload. Partial Scanner bundles, unverified identity changes and changed acquisition lengths cannot clear this comparison. For example, predeclare a comparison of the first-trimester stomach and bladder. This example makes no placement decision.

```sh
compare_abdomen() {
  comparison_dir=$1
  shift
  run_occupancy "$V/relationship_gate.py" "$CONTROL" "$AUDIT/report/audit.json" "$comparison_dir" \
    --candidate "$TRIAL" --claim stomach-bladder@base \
    --target pregnancy-first-normal--first-abdomen "$@"
}
compare_abdomen "$AUDIT/abdomen-scope"
# After collecting the evidence described below, use another fresh directory.
compare_abdomen "$AUDIT/abdomen-result" --evidence "$PROOF"
```

The first call should hold an unverified repair. Check `outcome.required` for the full ordered captures, including all affected sibling cases. Repeat `--claim` per relationship and case, `--target` per intended changed acquisition and `--protect` for additional controls outside the derived set. Prove every changed assembly and the shared uses of the claim. A target does not remove other controls. Add dependencies from the actual editable master to the plan when they extend beyond this registered study.

### Private evidence

Use JSON with these exact fields. The measurement gate checks the supplied records. The operator and independent reader remain responsible for the original captures, evidence references and judgments.

| Field | Contract |
| --- | --- |
| `control`, `trial`, `restored` | Each has `digest` (study manifest SHA-256) and `images` (acquisition ID to ordered array). Control and the independent return use the original digest. Trial uses the candidate digest. Supply exactly the required set each time. |
| One image record | `frame` is one-based. `scan` and `map` are distinct lowercase SHA-256 strings for grayscale and tissue. `support` is the fraction of coupled elements from 0 to 1. Use `filling/<ID>` for companion captures and the exact pulmonary plane ID from the output. |
| `reviews` | Map each required purpose to a record containing matching `purpose`, trial `study` digest, `reviewer`, `reason`, `evidence` reference and boolean `accepted`. Use `retest/<rule>@<case>` for each independent retest, `outside/<ID>` for an unintended image change and the exact key after `review: ` for a geometry or sampling review. Only `plaque-surface` can authorize the named residual in the plaque case. Preserve the underlying measurements. |
| `adverse` | An optional array of verified review records with `view` and purpose `lost-active-feature` or `false-identity`. Either blocks. Record contrary evidence even when every numerical target passes. |

Exit 1 blocks a regression, even when other evidence is incomplete. Exit 2 holds a decision for missing evidence, pending review or an unmet target. Exit 0 clears only the supplied comparison. Read `outcome.eligible` for verified relationships even when another declared target remains open. Shared missing evidence, an unreviewed change or a regression withholds credit. Follow the [teaching and release procedure](../../../docs/ultrasound/README.md#known-issues-and-the-v11-target) independently.

## Screen the 18 known issues

Use the setup through `run_occupancy` above. The [runner](validate_guides.py) defaults to the original 18 presets. Six retired tasks retain their original questions in the [retest ledger](../../../records/campaigns/ultrasound-guides-v1.0.1-retests.json). Check `issueOpen` before interpreting a flag. Add `--all` for all 116 or use `--preset` with one or more individual IDs, repeating the option for each. Read the [comparison and limits](../../../records/campaigns/ultrasound-validation.md#study-wide-review-of-116-presets) before interpreting the review queue.

```sh
run_occupancy "$V/test_validate_guides.py"
run_occupancy "$V/validate_guides.py" "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1/study" \
  --all > "$AUDIT/validation.json"
```

The default run leaves regression unverified. Only with captures for the exact selected study, set `CAMPAIGN_DIR` to the restored campaign directory and add `--campaign "$CAMPAIGN_DIR"` to the command. Including the campaign compares recorded alternates and full shared-volume trials even for a focused selection. Keep JSON private. Findings never affect exit status. Malformed inputs or execution errors fail the command. The report does not change any scan, teaching assessment or release decision.

- **Preset review** · `flagged` lists checks requiring review by preset. Inspect `cases[id].findings` at position `0` for 3D measurements, then at `saved` and adjacent one-based cuts. Each row retains its original `status`. Its `review` field distinguishes a retained flag, an assembly finding, a diagnostic with its reason, a clear observation or missing evidence. `rawFlagged` includes every original flag.
- **Assembly review** · `assemblyReviews` lists the shared region and volume variant, exact part pairs, measurements and the presets and patches that evaluated each relationship. An included preset can miss the contact entirely. Check [beam exposure](#inspect-the-current-study) separately.
- **Coverage** · `unexamined` refers to the registered study. The [companion tasks](guide_screen_tasks.py) specify the other 98 target sets. A single preset can have other lesson stops. Verify their own cues and alternate planes separately.

## Historical regional replay

After [checkout setup](../../../README.md#local-checkout), `uv run python tools/verify.py offline` includes the native raster tests. To run only those tests, use `uv run --offline --script experiments/ultrasound-sweep/volumetric/test_raster.py`. They use an isolated NumPy and trimesh environment, a C11 compiler and a synthetic box. The fixture needs no Workbench installation or mesh downloads.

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

The [raster tests](test_raster.py) check axis order, the exterior boundary, triangle distance and invalid input rejection. The [gestation check](gestation.py) regenerates [spinal echoes](../../../models/pregnancy_first_normal_worked/spinal_echoes.py) and the [maternal bladder](../../../models/pregnancy_late_ultrasound/maternal_bladder.py). It verifies each registered export in scene units, checks the original placement in millimetres and requires each native field to reproduce the issued bytes before applying its replacement. It prints the new mesh, volume and metadata hashes without writing into the installation.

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

Use the [read-only Workbench](../../../sites/workbench/README.md#regional-scanner) with the built viewer and the installed viewer inputs. In a second terminal, serve the pre-capture directory with the paths from the build.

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
the new sealed study. Append `--cardiac` to `physics-controls.mjs` and
`verify_regional_physics.py`. The complete report includes the paired checks.
Append the same flag to the [Workbench checks](../../../sites/workbench/README.md#regional-scanner).
Run `probe-sweep.mjs` on the registered v2 study.
Run `fidelity.mjs` on v2 only.
The unflagged comparison commands keep their original pins.
