# Compare a saved scan with a Protocol View

Use this private development benchmark when changing a regional scan, anatomy or renderer. The authored catalog supplies the grading criteria and matched images. A saved study carries only a subset. No Workbench server, campaign checkout or Gallery build is needed.

## Inspect the evidence

From the repository root with the Python environment installed, run the following commands. The private recovery receipt in `.local/ultrasound/recovery/README.md` describes the separate benchmark archive. Use `--root /path/to/empty-folder-after-extraction` to read a restored copy. Omit `--study` to inspect the catalog alone.

```sh
study=.local/ultrasound/v1/study
uv run --no-sync --with pillow==13.0.0 python -m med_assets.ultrasound.protocol_benchmark --study "$study"
uv run --no-sync --with pillow==13.0.0 python -m med_assets.ultrasound.protocol_benchmark --study "$study" --view abdomen-gallstones
```

The first command checks both editions, media bytes and decoding, overlay geometry, historical records, the regional manifest schema and saved capture hashes. It lists exact view IDs. The second gives the saved image path, authored rubric, guideline, clinical source credits and limits, generated targets, cues and original verdicts. Treat the whole output as private. Inspect generated images with their banner and credit visible. They illustrate intended appearance and never establish clinical support.

- The current catalog has 153 rubrics, including 19 held views. Use `--issued` for the 160-view v0.2 edition and its seven additional IDs. An alias helps navigation only. Keep the original station, side, repeat and question with the original ruling.
- The selected candidate has 116 presets. Only 21 embed rubrics and 14 carry paired target cues. The benchmark checks each cue against both original image hashes. Compare the catalog primary with the embedded primary before using coordinates. The saved selection has 86 identical keys, 27 absent and three different. A different or missing primary leaves a hold. One catalog view has no primary at all.
- The two 125-row direct-skin scorecards (`06ed6246` and `66b76d6b`), 115 original captures, 21 rulings and three pilot reviews with 28 matched frames have separate scopes. Inspect `historicalOnly` for the exact ID. Read the actor, evidence hashes, chapter, status and limitations. A technical gate, proposed exception or earlier acceptance grants no approval to a new scan. The reader checks recorded identities and scope. It does not recreate old gate computations or authenticate authors.

## Rate a new capture

1. Work on a separately restored [Scanner trial](../../sites/workbench/README.md). Specify the expected landmark and a counterexample. Fix pose, probe, window, seed, phase and console except for the variable under test. Check the standard saved plane and neighboring cuts. Record the display setting and any loss of visibility.
2. Inspect `definition.rubric` for required anatomy and exclusions, plane and framing, relative echogenicity and acoustic cues. Follow the view's proving checks. Keep each clinical comparison within its supported task, side and acquisition. Record uncertainties, missing proof and misleading cues. Review anatomy changes separately under [asset qualification](refinement-spec.md#qualification-and-acceptance).
3. Save only the returned `reviewTemplate` as a local JSON file. Leave `scope` intact. Fill in the reviewer, observation, any limiting factors in `caps`, and a Boolean `misleading`. Score anatomy, plane, echogenicity and acoustics separately with integers 0 through 4. Use null for unassessed. A missing score, any score below 3, a cap, a misleading cue or a scope hold blocks the numeric check. There is no averaging. A partial reference can inform a narrow comparison while the broader claim stays on hold.
4. Check the file with the same command and view plus `--review /path/to/private-rating.json`. A changed manifest, capture, edition, rubric or source binding requires fresh review. Keep the observation and supporting measurements with the trial. Only a [separate promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md) can change teaching. Share only authorized excerpts. A threshold result cannot replace independent review.

## Maintain the inputs

Keep the benchmark archive separate from regional player recovery. Under the private root, `replay/inputs/lessons/ultrasound-anatomy/protocol-views/` owns the catalog and overlays. `replay/baseline/` holds content-addressed media and original receipts. `benchmark/` supplies the scorecards, history checksums and supplemental clinical media. The sibling `qualification/` directory in the lesson is read only for historical evidence. No scratch path is required.

Edit new criteria in a working copy. Raise the rubric version when grading criteria change and compare editions with `require_rubric_versions` in [protocol_specs.py](../../src/med_assets/ultrasound/protocol_specs.py). Preserve the old archive and keep all historical records unchanged. Add positive and negative [contract fixtures](../../packages/contracts/README.md) for schema changes. Run the repository gates and verify the private command against a fresh extraction before replacing a local benchmark.
