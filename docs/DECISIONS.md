# Decisions and outstanding work

See [ADR 0008](adr/0008-promote-ultrasound-guides-by-pr.md) for promotion and the [regional decision register](ultrasound/README.md) for the current candidate.

- **Scope** · Cross-cutting decisions. [Asset reviews](../reviews/) own individual status. See [contribution and delivery](WORKFLOW.md#contribution-and-delivery) for work-item and GitHub ownership.

| Date | Scope | Decision or finding | Status | Reference |
|---|---|---|---|---|
| 2026-10-22 | Imported products | Original archive/member hashes remain immutable; current exceptions are explicit. | Accepted | [Import and exception contract](WORKFLOW.md#import-and-source-integrity) |
| 2026-10-23 | Original 62 exports | Scoped later studies do not promote failed or needs-revision original models. | Accepted | [Baseline decisions](../reviews/accounting/2026-10-23/baseline-decisions.json) |
| 2026-10-24 | Bounded study migration | The historical 36-study delivery established scoped bytes/evidence, not complete source reconstruction or anatomy/runtime approval. | Accepted with limits | Asset-owned bounded review records under [reviews](../reviews/) |
| 2026-10-24 | Removed pilot branches | Unique deleted-branch commits require the retained recovery bundle; ordinary merged history stays in Git. | Retained recovery | [Restoration](../sources/recovery/completed-pilots/README.md) |
| 2026-11-06 | Authored fetal inset | Retain the bounded noncanonical recipe and historical private review; further public model/image delivery is not planned. | Bounded study retained | [#194](https://github.com/qianyizhang/med-assets/issues/194), [PR #195](https://github.com/qianyizhang/med-assets/pull/195) |
| 2026-11-06 | Dental teaching | Retain the noncanonical FDI36 experiment. Unfulfilled caries/restoration and cleaning work is consolidated in one [plan](dental-atlas/PLAN.md), not accepted or scheduled. | Deferred plan | [#217](https://github.com/qianyizhang/med-assets/issues/217), [#228](https://github.com/qianyizhang/med-assets/issues/228), [PR #229](https://github.com/qianyizhang/med-assets/pull/229) |
| 2026-11-06 | Backup tooling | Accept tested tooling without claiming a completed remote backup; full-tree sync/readback is unverified and future execution needs its own authorization. | Tooling-only acceptance | [PR #231](https://github.com/qianyizhang/med-assets/pull/231) |
| 2026-11-06 | Repository ownership | Asset-owned recipes and second-pass entropy reduction are delivered. Published paths, independent quality gates and exact retained evidence remain intact. | Delivered | [#232](https://github.com/qianyizhang/med-assets/issues/232), [#234](https://github.com/qianyizhang/med-assets/issues/234) |
| 2026-11-06 | R2 payload storage | Verified public copies of 694 Git-pinned payloads; on-demand retrieval preserves paths and edits. Git/LFS recovery remains, and full-tree backup/history retirement is separate. | Delivered | [Readback evidence and scope](../transport/README.md#public-r2-downloads), [PR #246](https://github.com/qianyizhang/med-assets/pull/246) |
| 2026-12-03 | Universal atlas reuse | Adopt a native-first three-tier reuse hierarchy (unmodified canonical base, explicit parametric pose/state adaptation, bespoke pathology exception). Migrate active pins and retire baked duplicates instead of shipping byte-reconstruction diffs. | Accepted | [ADR 0003](adr/0003-universal-atlas-base-and-reuse.md), [RGC-007](../records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) |
