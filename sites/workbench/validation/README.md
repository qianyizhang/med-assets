# Workbench study validation

After [checkout setup](../../../README.md#local-checkout), `uv run python tools/verify.py offline` includes the native raster tests. To run only those tests, use `uv run --offline --script sites/workbench/validation/test_raster.py`. They use an isolated NumPy and trimesh environment, a C11 compiler and a synthetic box. The fixture needs no Workbench installation or mesh downloads.

## Inspect the current study

Build a private, report-only [assembly audit](audit_occupancy.py). It reads the selected `study/` and `filling/` in place. Start with the [registered regional study](../README.md#prepare-a-guided-study). Use a fresh output directory outside that installation. The helper supplies the optional scientific dependencies for these commands. Add `--offline` to `uv run` to use a prepared cache.

```sh
mkdir -p .artifacts
AUDIT=$(mktemp -d "$PWD/.artifacts/occupancy.XXXXXXXX")
run_occupancy() {
  uv run --no-sync --with scipy==1.18.1 --with trimesh==5.2.0 --with manifold3d==3.3.2 python -B -m "$@"
}
run_occupancy sites.workbench.validation.test_assembly_audit
run_occupancy sites.workbench.validation.audit_occupancy "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1" "$AUDIT/report"
run_occupancy sites.workbench.validation.test_assembly_audit --report "$AUDIT/report/audit.json"
```

Open `report/index.html` for the nine regions. Inspect a pair or part for the cropped model section, native sampling, materials, saved positions and source hashes. `audit.json` contains measurements, controls and locations. `exposure.csv` includes other acquisitions sharing each measured pair, including those with zero sampled hits. Keep all three files private. The final command checks the [registered examples](../../../records/campaigns/ultrasound-occupancy.md) and is deliberately separate from the release gates.

The [AssetKit readers](../../../src/assetkit/README.md#check-a-registered-assembly) work without a scanner. The [regional adapter](occupancy_fields.py) selects each variant and lesion separately, samples detail and lesion material IDs at native cell centers and uses the [beam screen](occupancy-rays.mjs) to estimate exposure. The [diagnostic sections](occupancy_sections.py) distinguish exact intersections from occupancy of the base grid. The main example in each region adds an independent raster comparison and a zero-thickness trace across its saved sweep. These measurements cannot establish what a learner identifies on grayscale. The [approved relationships](../../../records/campaigns/ultrasound-relationship-repairs.md#which-relationships-count) now govern a separate private comparison.

### Inspect adult heart connections

For the [adult heart investigation](../../../records/campaigns/ultrasound-heart-rebuild/baseline.md#what-the-source-connects), run these after the setup above. This report reads the selected study and leaves the relationship gate unchanged.

```sh
run_occupancy sites.workbench.validation.test_inspect_heart_paths
run_occupancy sites.workbench.validation.inspect_heart_paths "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1/study" > "$AUDIT/paths.json"
```

Each pair has a source intersection, shared grid centers and the count still labeled as blood. The [reader](inspect_heart_paths.py) picks a deep, uniquely assigned blood cell in each space and checks connectivity through blood cells belonging only to that pair. Read `faces` separately from `including_diagonals`. A null passage lacks an exclusive seed. A disconnected pair of seeds can miss a contact elsewhere. Inspect the interface and all components before drawing conclusions about a wall, valve or vessel.

## Compare a private repair

Use the setup and registered report from [Inspect the current study](#inspect-the-current-study). The [comparison](relationship_gate.py) runs separately from the report-only screen and the public release checks. Never overwrite the control, an earlier output or the [frozen ledger](../../../records/campaigns/ultrasound-relationship-v1.0.1.json) during a trial.

```sh
CONTROL="${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1"
run_occupancy sites.workbench.validation.test_relationship_sites
run_occupancy sites.workbench.validation.relationship_gate "$CONTROL" "$AUDIT/report/audit.json" "$AUDIT/baselines"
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
  run_occupancy sites.workbench.validation.relationship_gate "$CONTROL" "$AUDIT/report/audit.json" "$comparison_dir" \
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

## Screen selected presets

Use the setup through `run_occupancy` above. The [runner](validate_guides.py) defaults to the original 18 presets. Six retired tasks retain their original questions in the [retest ledger](../../../records/campaigns/ultrasound-guides-v1.0.1-retests.json). Check `issueOpen` before interpreting a flag. Add `--all` for all 116 or use `--preset` with one or more individual IDs, repeating the option for each. Read the [comparison and limits](../../../records/campaigns/ultrasound-validation.md#study-wide-review-of-116-presets) before interpreting the review queue.

```sh
run_occupancy sites.workbench.validation.test_validate_guides
run_occupancy sites.workbench.validation.validate_guides "${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1/study" \
  --all > "$AUDIT/validation.json"
```

The default run leaves regression unverified. Only with captures for the exact selected study, set `CAMPAIGN_DIR` to the restored campaign directory and add `--campaign "$CAMPAIGN_DIR"` to the command. Including the campaign compares recorded alternates and full shared-volume trials even for a focused selection. Keep JSON private. Findings never affect exit status. Malformed inputs or execution errors fail the command. The report does not change any scan, teaching assessment or release decision.

- **Preset review** · `flagged` lists checks requiring review by preset. Inspect `cases[id].findings` at position `0` for 3D measurements, then at `saved` and adjacent one-based cuts. Each row retains its original `status`. Its `review` field distinguishes a retained flag, an assembly finding, a diagnostic with its reason, a clear observation or missing evidence. `rawFlagged` includes every original flag.
- **Assembly review** · `assemblyReviews` lists the shared region and volume variant, exact part pairs, measurements and the presets and patches that evaluated each relationship. An included preset can miss the contact entirely. Check [beam exposure](#inspect-the-current-study) separately.
- **Coverage** · `unexamined` refers to the registered study. The [companion tasks](guide_screen_tasks.py) specify the other 98 target sets. A single preset can have other lesson stops. Verify their own cues and alternate planes separately.
