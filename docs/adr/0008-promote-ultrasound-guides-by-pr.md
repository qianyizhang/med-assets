# Promote ultrasound guides through a GitHub pull request

**Accepted · 2026-12-24**

[Scanner](../../sites/workbench/README.md#regional-scanner) supports local review. [Development](../../sites/workbench/README.md#historical-playback) is archived.
[Guides](../../sites/workbench/guides/README.md) is the learner-facing player.
Saving a candidate, verifying a study or upgrading its format leaves the teaching
selection unchanged.

## Promotion

1. Open a GitHub PR for the named learner task. Include the selected source and
   recipe changes, study digest, guide steps and relevant checks. Identify the
   previous selection so a reviewer can compare or restore it.
2. Attach a small [PR artifact](../WORKFLOW.md#contribution-and-delivery) from the
   tested commit. Choose the matched views or short sequence that demonstrates
   the change. Include a failure or limitation when it affects acceptance. Keep
   private or restricted media local and describe any resulting evidence gap.
3. Record the decision, scope, unresolved limits and one reusable lesson in the
   PR. Link the owning assessment or campaign record for findings that must
   survive review. Keep decisive evidence under [retention](../WORKFLOW.md#retention)
   independently of the preview.
4. Promote only the explicitly approved selection by merging the PR. A hold
   leaves the prior guide in place. Gallery publication is a separate decision.

## Lesson from the regional format change

The same saved scan can replay without its original review interface. Keep the
source identity, settings and evidence needed to reproduce it. Retire superseded
review controls and temporary sessions when their work ends. The two fetal
paths now travel with the v2 study, so both viewers can play them without a
second registry in the browser.

We retired the original-anatomy switch, receiver comparison and historical
image picker after review. Revision `9a43a5c2` records the last UI with them.
A receiver setting that affects a saved scan stays with the preset. Local
frequency checks run separately, so reviewing a tuned image cannot change
which scan opens for the next reader.
