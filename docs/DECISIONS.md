# Repository decisions

| Decision | Contract |
| --- | --- |
| [0001 · Package identity](adr/0001-decouple-asset-identity-from-git-paths.md) | Resolve a revision and export independently of its directory. |
| [0002 · Runtime ownership](adr/0002-promote-runtime-code-into-deep-modules.md) | Share runtime code and preserve recipe inputs at their issued coordinates. |
| [0003 · Universal atlas](adr/0003-universal-atlas-base-and-reuse.md) | Prefer the base or a named part, then a pose, then distinct geometry. [Posture review](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) |
| [0007 · AssetKit lifecycle](adr/0007-assetkit-lifecycle.md) | Select a maintained default and justify retained revisions. |
| [0008 · Ultrasound Guides](adr/0008-promote-ultrasound-guides-by-pr.md) | Promote a reviewed selection by PR. [Pages](../sites/workbench/delivery/README.md#github-pages-from-main) publishes from `main`. Gallery publication stays separate. |

**Ultrasound playback retirement · December 2026.** [Gallery](gallery/README.md) hosts teaching collections and the selected Guides player. [Guides and Scanner](../sites/workbench/README.md) share the regional study. [AssetKit](../reviews/ultrasound/README.md) checks Library exports and evidence independently. Keep Worked case definitions and simulations with their owners. The packed player and Development UI require [historical replay](../sites/workbench/README.md#historical-playback).

**Rebuild and replay · December 2026.** Keep [Guides source reconstruction](../sites/workbench/README.md#rebuild-guides-from-source) and [scanner capture, sealing and paired controls](../experiments/ultrasound-sweep/volumetric/README.md#reproduce-the-registered-scans) executable. Test each study with its own pins. Gallery checks one candidate across two origins. Use the original revision for the [paired Gallery v10 comparison](../sites/anatomy-gallery/README.md#replay-frozen-v10). Preserve model recipes, release pins and [private recovery](../transport/README.md#private-recovery).

See [asset reviews](../reviews/) for individual findings, the [regional decision register](ultrasound/README.md#decision-register) for Ultrasound Anatomy and the [backlog](../records/work-items/backlog.md) for open work.

## Earlier decisions and recovery records

| Date | Scope | Decision or finding | Status | Reference |
|---|---|---|---|---|
| 2026-10-22 | Imported products | Original archive/member hashes remain immutable; current exceptions are explicit. | Accepted | [Import and exception contract](WORKFLOW.md#import-and-source-integrity) |
| 2026-10-23 | Original 62 exports | Scoped later studies do not promote failed or needs-revision original models. | Accepted | [Baseline decisions](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/accounting/2026-10-23/baseline-decisions.json) |
| 2026-10-24 | Bounded study migration | The historical 36-study delivery established scoped bytes/evidence, not complete source reconstruction or anatomy/runtime approval. | Accepted with limits | [October review records](https://github.com/qianyizhang/med-assets/tree/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews) |
| 2026-10-24 | Removed pilot branches | Unique deleted-branch commits require the retained recovery bundle; ordinary merged history stays in Git. | Retained recovery | [Restoration](../sources/recovery/completed-pilots/README.md) |
| 2026-11-06 | Authored fetal inset | Retain the bounded noncanonical recipe and historical private review; further public model/image delivery is not planned. | Bounded study retained | [#194](https://github.com/qianyizhang/med-assets/issues/194), [PR #195](https://github.com/qianyizhang/med-assets/pull/195) |
| 2026-11-06 | Dental teaching | Retain the noncanonical FDI36 experiment. Unfulfilled caries/restoration and cleaning work is consolidated in one [plan](dental-atlas/PLAN.md), not accepted or scheduled. | Deferred plan | [#217](https://github.com/qianyizhang/med-assets/issues/217), [#228](https://github.com/qianyizhang/med-assets/issues/228), [PR #229](https://github.com/qianyizhang/med-assets/pull/229) |
| 2026-11-06 | Backup tooling | Accept tested tooling without claiming a completed remote backup; full-tree sync/readback is unverified and future execution needs its own authorization. | Tooling-only acceptance | [PR #231](https://github.com/qianyizhang/med-assets/pull/231) |
| 2026-11-06 | Repository ownership | Asset-owned recipes and second-pass entropy reduction are delivered. Published paths, independent quality gates and exact retained evidence remain intact. | Delivered | [#232](https://github.com/qianyizhang/med-assets/issues/232), [#234](https://github.com/qianyizhang/med-assets/issues/234) |
| 2026-11-06 | R2 payload storage | Verified public copies of 694 Git-pinned payloads; on-demand retrieval preserves paths and edits. Git/LFS recovery remains, and full-tree backup/history retirement is separate. | Delivered | [Readback evidence and scope](../transport/README.md#public-r2-downloads), [PR #246](https://github.com/qianyizhang/med-assets/pull/246) |
