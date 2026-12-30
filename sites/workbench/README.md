# Ultrasound Workbench

[Guides](guides/README.md) teaches the selected study. Scanner opens the same scans with additional probe, console and anatomy controls. [Development](#development) reopens an earlier local snapshot on demand. See the [v1.0.1 release, review method and limits](../../docs/ultrasound/README.md).

## Open a prepared Workbench on macOS

Use the [matching v1.0.1 package](../../docs/ultrasound/release-v1.0.1.md#replay-and-rollback) with this checkout. When the installed service still serves v1.0, set `WORKBENCH_DATA` to the separate parent of the restored candidate’s `v1/` directory. Keep the original installation for rollback.

From the repository root use [Node 24 and the locked environment](../../README.md#local-checkout). If the installed service is stopped, run

```sh
npm run workbench:build
sites/workbench/workbench guides --check
sites/workbench/workbench guides
```

Open [Guides](http://127.0.0.1:8866/) or [Scanner](http://127.0.0.1:8866/scanner/). Both screens share one read-only server and compiled bundle. Control–C stops a foreground server. Use [launch.command](launch.command) for a separate Scanner session on a free port.

### Check or refresh a running preview

After building, run `sites/workbench/workbench guides --check-live` (add `--port PORT` for another listener). This validates the local inputs and compares both served pages, compiled assets and session against the verified build mounted with those inputs. The server keeps the frontend in memory. A browser reload alone cannot pick up a rebuild. Use `--check` for an offline preflight.

If the check reports a mismatch, confirm the intended checkout and study before interrupting a preview. Restart a foreground server with Control–C and `sites/workbench/workbench guides`. For the installed macOS job, confirm its command points to this checkout, then explicitly refresh it with `launchctl kickstart -k "gui/$(id -u)/local.med-assets.guides-8866"`. Once it is listening, repeat `--check-live` and reload the browser. Neither check restarts a service.

## Prepare a guided study

Both screens use `$WORKBENCH_DATA/v1`, defaulting to `.local/ultrasound/v1`. Pass `--data` for the exact folder containing [the four input directories](guides/README.md#build-and-serve). Only authorized local users can supply clinical media. Keep private packages and their checksums outside Git. Use a fresh output path for each command.

```sh
WB=sites/workbench/workbench
"$WB" recovery pack .local/ultrasound/v1 "$NEW_ZIP"
# Supply the digest recorded at creation, independently of the file under test.
"$WB" recovery restore "$NEW_ZIP" "$SHA256" "$RESTORED/v1"
"$WB" guides --data "$RESTORED/v1" --build "$RESTORED/v1/builds" --check
"$WB" scanner --data "$RESTORED/v1" --build "$RESTORED/v1/builds" --check
```

The package contains the registered v2 study, companion valve control, selected references and any verified AI illustration set, locked viewer and the shared compiled interface. The matching checkout and Python environment supply the verifier and loopback server. [Recovery](recovery.py) checks archive identity before extraction and all selections before installing. An edited study cannot replace the default selection through this command.

Match the archive to its recorded checkout. Historical archives can have the same study digest and different reference licenses or viewer inputs. For current experiments, pack the verified current installation and restore into a fresh directory as above. Keep historical pins intact. Use [trial replay](../../docs/ultrasound/protocol-benchmark.md#replay-an-isolated-trial) to check a separate Scanner comparison against its original evidence.

## Regional scanner

For a trial, edit a separate restored `study/` and its declared payloads, update changed checksums and run `sites/workbench/workbench scanner --study "$TRIAL/study" --port 0`. Only an explicit [promotion PR](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) changes teaching. The four exploratory controls stay in Scanner. Both screens use the same [regional modules](../../packages/ultrasound-runtime/regional/).

Use the same `--study` override for sealed v1 saved scans. Motion requires a v2 study. The [format upgrader](regional_study.py) remains available for old inputs. It adds orientation and sweep paths without changing the source. Never transfer a previous assessment by view ID alone.

## Check both launchers

With Chrome and Playwright configured via `MODEL_SURVEY_BROWSER` and `MODEL_SURVEY_PLAYWRIGHT_MODULE`, run these checks in the repository root. Supply a sealed cardiac study as the optional argument for saved-scan replay. The second command uses the running service.

```sh
node sites/workbench/tests/prepared.mjs .local/ultrasound/replay/cardiac
node sites/workbench/tests/fidelity.mjs http://127.0.0.1:8866/scanner/ "$FRESH_OUTPUT"
```

Automated checks that launch Guides or Scanner omit HTTP 200 access lines.
Set `WORKBENCH_LOG_REQUESTS=all` to trace every request. Errors and rejected
requests stay visible in both modes. Manually launched servers log all requests by default.

The first check compares registered sweeps on both screens and verifies isolation of the trial session. The second runs frequency comparisons and GPU timing in the test page. For current scan comparisons, use the [local Protocol View benchmark](../../docs/ultrasound/protocol-benchmark.md) with the trial study. For historical qualification reports and preparation commands, use [the prior checkout](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/sites/workbench/README.md#read-only-qualification).

## Development

The Development dashboard is retired from authoring. Its last read-only copy travels with the frozen player. Use [Guides and Scanner](#prepare-a-guided-study) for new work, `uv run python -m assetkit.ultrasound.gallery` to check admitted exports and reviewed uses, and the [Worked checks](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review) for case evidence and acquisition behavior.

After starting the [Development server](#build-and-serve), open the [local Workbench](http://127.0.0.1:8874/development/) to see which sweeps reuse a mesh and what the saved assessment supports for the selected sweep. The [pregnancy torso comparison](http://127.0.0.1:8874/development/assets.html?panel=review&batch=asset-reviews%2Fpregnancy-torsos-wave-5a%2Freviews.json&compare=1#sweep/pregnancy-early//torso/1) has three shapes and eleven separate teaching uses. The [right internal jugular vein review](http://127.0.0.1:8874/development/assets.html?panel=review#sweep/carotid-right//internal_jugular_vein_right/1) opens directly to its saved evidence.

- **Review** groups teaching uses by verified mesh digest and physical scale. Expand a group or step through one use at a time. Each use retains its exact export, task, frame and witness. Compare keeps one physical scale across the shapes. The centered overlay aligns bounding-box centers. Read any recorded substitution evidence before drawing conclusions about reuse across stages.
- **Assets** opens a governed owner, revision, export and its declared uses. Follow the links to the recipe, exact acquisition and saved comparison where supplied. Case-local models and unmet geometry requirements stay visible in the same inventory.
- **Coverage** follows the verified Wave 5 checkpoint. Standalone sweeps meet the gate, need task assessment, or have structural gaps. Approved exceptions name the part, reason and approver. Worked, duplex and standalone cardiac have their own wave denominators.

Use **Standalone sweeps** for motion, matched B-mode frames and cardiac playback. **Worked tours** opens the saved visits. **Carotid duplex** appears when the release includes it. For a batch, use the [offline comparison deck](../../experiments/ultrasound-sweep/README.md#review-a-renderer-change). Its keyboard controls, marks and private notes work without a running server.

Review is read-only. The [ultrasound teaching contract](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review) defines the assessments. The [sealed review packages](../../experiments/ultrasound-sweep/development/asset-reviews/) retain their authored paths and evidence.

## Build and serve

Run `sites/workbench/workbench serve` and open [Development](http://127.0.0.1:8874/development/). The verified installation under `.local/ultrasound/development/current` includes the old player, so its recorded frame links work offline. Use `--output` to select another verified snapshot root. Stop with Control–C. The v1.0 study and Gallery build have no dependency on this server.

With the browser environment above, `sites/workbench/workbench check` exercises the archived review, chapter evidence, coverage, geometry provenance and playback together. The separate `check-assets` command has retired. For the original build procedure, read `git show 5af68c19:sites/workbench/README.md`.

### Recover the frozen player

Keep the private playback ZIP, checksum, source revision and replay inputs together. Follow the private recovery receipt under `.local/ultrasound/recovery/`. Verify the ZIP against the receipt and extract it to an empty directory. Link the extracted build's `portable/ultrasound-player` directory as `current` within that directory. Pass the directory containing the link to `sites/workbench/workbench serve --output "$RESTORED" --port 0`. Run `sites/workbench/workbench check "$ORIGIN"` against the printed loopback origin, then the three [Worked geometry checks](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review).

Keep the installed copy until an approved private backup on independent storage passes this restore and playback check. The local ZIP shares the installation disk. Preserve private studies and licensed media outside public distribution.

## Worked coverage

Coverage opens each canonical Worked visit at its registered frame and labels held chapters as ordinary playback at their saved frames. The standalone scope rows link to any duplex and cardiac indexes included in the canonical release. The [Wave 5B closeout ledger](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) records the inherited use and hold scopes.

The snapshot serves its own recorded checkpoint. The [Library selection](../../reviews/ultrasound/README.md) independently binds model uses to their reviewed geometry. Rebuilding historical tours requires the source revision recorded with that release.
