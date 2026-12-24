# Ultrasound Workbench

[Guides](guides/README.md) teaches the selected study. Scanner opens the same scans with additional probe, console and anatomy controls. [Development](#development) reopens an earlier local snapshot on demand. See the [v1.0 candidate, review method and limits](../../docs/ultrasound/README.md).

## Open a prepared Workbench on macOS

From the repository root, use [the supported runtimes](../../README.md#local-checkout). Build both interfaces with Node 24, then run each in its own terminal if the installed jobs are stopped.

```sh
npm run guides:build
npm run workbench:build
sites/workbench/workbench guides --check
sites/workbench/workbench scanner --check
sites/workbench/workbench guides
sites/workbench/workbench scanner --no-open
```

Open [Guides](http://127.0.0.1:8866/) or [Scanner](http://127.0.0.1:58026/#/volumetric?view=pregnancy-mid-normal--four-chamber). Double-click [launch.command](launch.command) for Scanner on a free port. Both servers are read-only. Use Control–C to stop a foreground session.

## Prepare a guided study

Both launchers use `$WORKBENCH_DATA/v1`, defaulting to `.local/ultrasound/v1`. Pass `--data` for the exact folder containing [the four input directories](guides/README.md#build-and-serve). Only authorized local users can supply clinical media. Keep private packages and their checksums outside Git. Use a fresh output path for each command.

```sh
WB=sites/workbench/workbench
"$WB" recovery pack .local/ultrasound/v1 "$NEW_ZIP"
# Supply the digest recorded at creation, independently of the file under test.
"$WB" recovery restore "$NEW_ZIP" "$SHA256" "$RESTORED/v1"
"$WB" guides --data "$RESTORED/v1" --build "$RESTORED/v1/builds/guides" --check
"$WB" scanner --data "$RESTORED/v1" --build "$RESTORED/v1/builds/scanner" --check
```

The package contains the registered v2 study, companion valve control, selected references, locked viewer and both compiled interfaces. The matching checkout and Python environment supply the verifier and loopback servers. [Recovery](recovery.py) checks archive identity before extraction and all selections before installing. An edited study cannot replace the default selection through this command.

## Regional scanner

For a trial, edit a separate restored `study/` and its declared payloads, update changed checksums and run `sites/workbench/workbench scanner --study "$TRIAL/study" --port 0`. Only an explicit [promotion PR](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) changes teaching. The four exploratory controls stay in Scanner. Both screens use the same [regional modules](../../packages/ultrasound-runtime/regional/).

Use the same `--study` override for sealed v1 saved scans. Motion requires a v2 study. The [format upgrader](regional_study.py) remains available for old inputs. It adds orientation and sweep paths without changing the source. Never transfer a previous assessment by view ID alone.

## Check both launchers

With Chrome and Playwright configured via `MODEL_SURVEY_BROWSER` and `MODEL_SURVEY_PLAYWRIGHT_MODULE`, run `node sites/workbench/tests/prepared.mjs`. It starts temporary servers and checks both registered sweeps. For matched frequency crops and GPU timings, run `node sites/workbench/tests/fidelity.mjs http://127.0.0.1:58026/ "$FRESH_OUTPUT" --cardiac`. Keep local diagnostics out of the teaching UI.

## Read-only qualification

The old qualification dashboard, browser writes and candidate forks are retired. Use [the CLI](qualification.py) only for historical reports. Set `INPUTS` and `BASELINE` to the original prepared inputs and adopted installation for that report. Historical checks do not qualify the current study.

## Find unresolved checks

Use `--view` for one Protocol View and `--gate` for one gate. The report evaluates the full snapshot first. Filtering keeps the snapshot and selected capture identities. JSON is the default. CSV includes one row per check.

```sh
WB=sites/workbench/workbench
"$WB" qualification report --list-checks --gate G6
"$WB" qualification report --inputs "$INPUTS" --baseline "$BASELINE" --only-blocking --csv
"$WB" qualification report --inputs "$INPUTS" --baseline "$BASELINE" --view carotid-normal--right-cca-gray --gate G6 --strict
```

With `--strict`, unresolved selected checks exit 1 after printing the report. Passing, exempt and inapplicable checks do not block. Invalid requests exit 2.

## Development

After starting the [Development server](#build-and-serve), open the [local Workbench](http://127.0.0.1:8874/development/) to see which sweeps reuse a mesh and what the saved assessment supports for the selected sweep. The [pregnancy torso comparison](http://127.0.0.1:8874/development/assets.html?panel=review&batch=asset-reviews%2Fpregnancy-torsos-wave-5a%2Freviews.json&compare=1#sweep/pregnancy-early//torso/1) has three shapes and eleven separate teaching uses. The [right internal jugular vein review](http://127.0.0.1:8874/development/assets.html?panel=review#sweep/carotid-right//internal_jugular_vein_right/1) opens directly to its saved evidence.

- **Review** groups teaching uses by verified mesh digest and physical scale. Expand a group or step through one use at a time. Each use retains its exact export, task, frame and witness. Compare keeps one physical scale across the shapes. The centered overlay aligns bounding-box centers. Read any recorded substitution evidence before drawing conclusions about reuse across stages.
- **Assets** opens a governed owner, revision, export and its declared uses. Follow the links to the recipe, exact acquisition and saved comparison where supplied. Case-local models and unmet geometry requirements stay visible in the same inventory.
- **Coverage** follows the verified Wave 5 checkpoint. Standalone sweeps meet the gate, need task assessment, or have structural gaps. Approved exceptions name the part, reason and approver. Worked, duplex and standalone cardiac have their own wave denominators.

Use **Standalone sweeps** for motion, matched B-mode frames and cardiac playback. **Worked tours** opens the saved visits. **Carotid duplex** appears when the release includes it. For a batch, use the [offline comparison deck](../../experiments/ultrasound-sweep/README.md#review-a-renderer-change). Its keyboard controls, marks and private notes work without a running server.

Review is read-only. The [ultrasound teaching contract](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review) defines the assessments. The [sealed review packages](../../experiments/ultrasound-sweep/development/asset-reviews/) retain their authored paths and evidence.

## Build and serve

Run `sites/workbench/workbench serve` and open [Development](http://127.0.0.1:8874/development/). The verified installation under `.local/ultrasound/development/current` includes the old player, so its recorded frame links work offline. Use `--output` to select another verified snapshot root. Stop with Control–C. The v1.0 study and Gallery build have no dependency on this server.

With the browser environment above, `sites/workbench/workbench check` exercises Review and playback. Use `sites/workbench/workbench check-assets` for the extended inventory checks. For the original build procedure, read the local snapshot with `git show 5af68c19:sites/workbench/README.md`.

## Worked coverage

Coverage opens each canonical Worked visit at its registered frame and labels held chapters as ordinary playback at their saved frames. The standalone scope rows link to any duplex and cardiac indexes included in the canonical release. The [Wave 5B closeout ledger](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) records the inherited use and hold scopes.

See the [Worked slicer](../../experiments/ultrasound-sweep/worked_slicer/README.md) for assembly and verification.
