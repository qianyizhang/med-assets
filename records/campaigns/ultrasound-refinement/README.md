# Ultrasound trial decisions

Use the [selected regional study](../../../docs/ultrasound/README.md#make-a-change) for new work. This ledger records what the closed campaigns established. Commit `d93db106` contains the [original records](https://github.com/qianyizhang/med-assets/tree/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement). Their temporary paths describe the runs at that time.

| Decision | What carries forward |
| --- | --- |
| Liver and kidney surface trials | Smoothing can improve an outline while reversing faces or shifting a protected cut. Keep the original when either check fails. Compare [the dome](pretrial/matched-dome.webp) and [the matched kidney views](wave-1/matched-surfaces.webp) at fixed scale. |
| CT and authored anatomy | Keep controls referenced by an export or measurement, including the [scoped pancreas assessment](wave-2a/pancreas/orientation-r02/README.md). The [asset map](../../../docs/ultrasound/asset-map.md) identifies live dependencies, including breast inputs still labeled as trials. |
| Standalone sweeps | [Wave 5A](wave-5a/README.md) closed 215 governed uses and five procedural exceptions. Preserve the [pancreas quality exception](wave-5a/pancreas-quality-exception.json) at its named scope. |
| Worked visits | The [thyroid pilot](wave-5b-trial/README.md) and [Wave 5B decisions](wave-5b/README.md) govern specific chapter bindings. The [combined closeout](wave-5-closeout.md) records the 388 registered and 22 ordinary-playback chapters. Retain the original holds. |
| B-mode and review | Saved display settings, exact rendering inputs and independent checks are separate from the review interface. Keep matched controls and negative results. Use the [Protocol View benchmark](../../../docs/ultrasound/protocol-benchmark.md), [paired player checks](../../../sites/workbench/README.md#check-both-launchers) and [promotion decision](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md). |

## Source recovery

The Wave 5 tip `bc7685d4` was compared with compact landing `23465228`. The differences were path portability, corresponding hashes and handoff text. The cleanup at `dd11ea99` removed obsolete experiments and their LFS rule. The same removals were present on main. Neither branch required an import.

For the exact source history, the maintainer’s private `ultrasound-source-8fff468b.bundle` restores both former branch tips. The local recovery receipt contains its digest and restore commands. LFS payloads require the separate object cache. Both tips were checked against hydrated payloads at retirement. The bundle contains no guarantee for every intermediate LFS version.

Keep the exception decisions and chapter evidence with their readers. The [six load allowances](wave-5a/README.md#standalone-pregnancy-load-budgets) belonged to the retired standalone player. The [Library selection](../../../reviews/ultrasound/README.md) replaces the transition gate. The [frozen viewer](../../../sites/workbench/README.md#development) retains its own checkpoint. Refer to the [original survey](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/campaigns/ultrasound-refinement/wave-5-survey.json) for the historical counts.
