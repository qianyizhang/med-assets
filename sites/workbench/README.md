# Ultrasound Workbench

[Guides](guides/README.md) teaches the selected study. Scanner opens the same scans with additional probe, console and anatomy controls. [Development](#development) is archived. See the [v1.0.1 release, review method and limits](../../docs/ultrasound/README.md).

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

## Rebuild Guides from source

For v1.0.1 use the [private source archive](../../docs/ultrasound/release-v1.0.1.md#replay-and-rollback) and a fresh output directory. The [builder](rebuild.py) compiles both players, renders 116 saved presets with Scanner and verifies the issued study digest before creating the selected site. It uses authored regional fields, meshes, poses, sweeps, valve inputs, the locked viewer and licensed references. It does not reconstruct donor anatomy or create clinical media. The private archive also holds the original comparison images. Scanner receives no PNGs in the draft study. The builder adds the prior images only after rendering.

Install the [locked workspace](../../README.md#local-checkout) and set the [browser variables](#check-both-launchers). The reference run used Chrome 159.0.8154.113 with Metal on macOS. Run in Bash from the repository root with the private archive available. No installed player or existing release packs are needed.

```bash
set -euo pipefail
umask 077
archive=.local/ultrasound/recovery/guides-sources-v1.0.1.tar.zst
printf '%s  %s\n' c6876518fcc523aaa27af5d5039c51080378dde4b2d9985ec9896da8b40eb49b "$archive" | shasum -a 256 -c -
mkdir -p .artifacts
work=$(mktemp -d "$PWD/.artifacts/guides.XXXXXXXX")
mkdir "$work/source"
zstd -dc "$archive" | tar -xf - -C "$work/source"
uv run --locked python -m sites.workbench.rebuild "$work/source" "$work/result"
data="$work/result/v1"
for player in guides scanner; do
  sites/workbench/workbench "$player" --data "$data" --build "$data/builds" --check
done
```

Expect study `01bb141c…`, 24 freshly built packs and 364 verified release members. [Compare the selected site](delivery/README.md#build-the-release-candidate) at `$work/result/selected` against the [Pages build](delivery/README.md#github-pages-from-main) from this checkout. Keep `v1/`, `frames/` and source material private. A browser or GPU change can alter PNG bytes. Stop on any mismatch and retain the original selection. This command does not install or publish anything.

To recreate the inputs if the source archive is missing, run `uv run --locked python -m sites.workbench.rebuild --export-inputs "$verified/v1" "$work/source"` against a verified v1.0.1 package with its builds and a fresh destination. This optional extraction leaves out compiled files, release packs, the sealed manifest and all current capture images. Preserve the source archive separately from [rollback](#prepare-a-guided-study).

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

For a consolidated pre-release package, follow the private recovery receipt in `.local/ultrasound/recovery/README.md`. Verify the container, extract to fresh storage and verify the individual ZIP before invoking the recorded checkout’s restore command. Keep both levels of checksums independent of the files being restored.

Match the archive to its recorded checkout. Historical archives can have the same study digest and different reference licenses or viewer inputs. For current experiments, pack the verified current installation and restore into a fresh directory as above. Keep historical pins intact. Use [trial replay](../../docs/ultrasound/protocol-benchmark.md#replay-an-isolated-trial) to check a separate Scanner comparison against its original evidence.

## Regional scanner

For a trial, edit a separate restored `study/` and its declared payloads, update changed checksums and run `sites/workbench/workbench scanner --study "$TRIAL/study" --port 0`. Only an explicit [promotion PR](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) changes teaching. The four exploratory controls stay in Scanner. Both screens use the same [regional modules](../../packages/ultrasound-runtime/regional/).

Use the same `--study` override for sealed v1 saved scans. Motion requires a v2 study. The [format upgrader](regional_study.py) remains available for old inputs. It adds orientation and sweep paths without changing the source. Never transfer a previous assessment by view ID alone.

## Validate a study

Use [study validation](validation/README.md) for the private assembly audit, relationship gate and preset screens. These commands need no running server. Use the [volume recipes](../../experiments/ultrasound-sweep/volumetric/README.md#reproduce-the-registered-scans) for v0.3 and cardiac capture, sealing and physics reports. The [current rebuild](#rebuild-guides-from-source) independently checks the v2 seal.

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

Use Guides and Scanner for regional studies. The [Library selection](../../reviews/ultrasound/README.md)
and [case simulations](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review)
have independent checks. This launcher no longer serves or tests historical tours.

### Historical playback

For an investigation that requires the frozen UI, use the
[launcher and instructions at e1a025ab](https://github.com/qianyizhang/med-assets/blob/e1a025ab8534e97a2350877a251b9b10c1a751b5/sites/workbench/README.md#recover-the-frozen-player)
in a separate checkout. Use the original private recovery receipt under
`.local/ultrasound/recovery/`. Its launcher commands refer to that checkout.
Verify `last-playback-5af68c19.zip` before extracting to a fresh directory.
Keep the private installation, ZIP, source revision and replay inputs until
an independent backup passes restore and playback. The local ZIP shares the installation disk.

Before retiring the launcher, the December 30 replay checked 32 visits,
410 chapters, 28 donor sweeps and 73 exact scan/reference pairs. The original
388 registered chapters and 22 playback-only chapters retain their recorded
limits. This check established replay behavior only.
