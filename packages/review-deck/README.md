# Offline review decks

Use the [repo skill](../../.agents/skills/build-review-deck/SKILL.md) for a new report. The skill owns the [deck glossary](../../.agents/skills/build-review-deck/GLOSSARY.md) and [accepted design](../../.agents/skills/build-review-deck/DESIGN.md). This package implements those choices for all generated decks.

Run with Node 24 from the repository root. No package install, server, CDN or browser framework is needed. Choose a fresh ignored directory. Keep the generated HTML and its media together.

## Teaching review

For flagged learner views, build the [question-led comparison](../../.agents/skills/build-review-deck/DESIGN.md#teaching-review) and the evidence deck together.

```sh
node packages/review-deck/scaffold.mjs --teaching .artifacts/teaching-example
# Replace the synthetic example in deck.json and supply the local images.
node packages/review-deck/teaching.mjs .artifacts/teaching-example/deck.json
```

Open `index.html` to compare each example with the saved view, filter by severity and examine causes and rechecks. **Evidence deck** opens the same view in `deck.html` with Focal, Pair, notes and marks. Both pages come from one manifest. Rebuild with [teaching.mjs](teaching.mjs) or `writeTeachingReview(input, directory)`. The basic builder alone produces only the evidence page.

Use the [standard fields](#input-contract) plus the following. See the [executable fixture](scaffold.mjs).

| Owner | Teaching fields |
| --- | --- |
| Deck | `revision` identifies the tested inputs. The builder adds Teaching review and nonempty severity scopes before any custom scopes. |
| View | Use one acquisition per view. `initial` names the current variant explicitly. `question` asks for the learner action, `check` describes the evidence check, and `limit` states the current failure and consequence. `review` contains `severity` (Misleading, Unusable or Limited), `cause`, `confidence`, `test` (observation or explicit unknown) and `recheck`. Keep replay settings in `details`. |
| Reference | Supply `kind` (acquired, illustration, ai or simulation), `look` (how to find the landmark), `scope` (what it supports), `credit`, and an optional HTTPS `url`. Include rights and limits. The first full image opens on the reading page. Panel crops stay in the evidence deck. If a comparison is missing, use the basic deck with the gap stated until an appropriate example is available. |
| Variant | For every other image declare `role` (neighbor or trial) and `observation`. Pin the overlay to that exact image. An exploratory trial never replaces the current view. Use the basic deck for grouped acquisitions. |
| Either image | Optional `locator` is [center X, center Y, width, height] in percentages of the full image from the top left. It must fit the image. A reference `box` instead uses the pixel convention below. |

Confirm each pairing, credit, scope and view link. Switch variants with the map on, compare at the original teaching size, and test a stale pin and an unknown view. For regional ultrasound follow the [controlled experiment procedure](../../docs/ultrasound/protocol-benchmark.md#run-a-controlled-comparison). Keep private images, observations and any exported notes local.

For a completed trial, use `details` to distinguish the original task, independent reading, remaining error and decision. The severity badge and filter describe the saved image even when another variant is selected. Put a specific observation under each variant and the conclusion across variants in `review.test`. Collect blinded readings separately before showing this page, since even the question and locator can give away an answer.

## Technical comparison

```sh
node packages/review-deck/scaffold.mjs .artifacts/alignment-study
# Replace the sample manifest and plates with the report's own evidence.
node packages/review-deck/build.mjs .artifacts/alignment-study/deck.json .artifacts/alignment-study/index.html
node --test packages/review-deck/build.test.mjs
```

Open the resulting HTML in Chrome. The scaffold takes a **new directory**. The builder validates inputs before replacing the selected HTML and bundles its own UI. Keep images and linked evidence at their original relative paths. Keep restricted evidence and exports local.

## Evidence and storage

The builder pins files at generation time. Rebuild from validated inputs after a file change. Keep the deck ID, view IDs and page address stable when replacing a report. Notes and marks use separate browser storage keys scoped to the deck ID and view. Each export maps view IDs to nonempty values. Export before moving the file or changing profiles.

## Input contract

Use [the executable example](scaffold.mjs) for a small manifest or call `writeDeck(input, output)` from a source-specific generator. Source owners verify and authorize the evidence. The renderer consumes plain text and local paths relative to the output page, within the checkout. It checks file presence, optional image pins, references and unique IDs. It does not judge the images.

- **Deck** · Stable `id`, short `title`, ordered `views`. Optional `scopes` contain a unique `name` and ordered view `ids`. The first scope opens initially. All views is supplied automatically. Optional short `labels` customize scan, clinical, control, target, plain and layer names.
- **View** · Stable `id`, `title`, `group`, `question`, `check`, `limit`, nonempty `variants` and `references`. Supply a `target` image or a `missing` explanation. Optional `initial` selects a variant by ID. Add `context`, `flags` (strings), `details` (title and body) and an `evidence` file as needed.
- **Variant groups** · When a second acquisition has its own evidence for the same question, put its variant IDs in one optional `variantGroups` entry with its own `check`, `limit`, `references` and `target` or `missing` reason. Supply any flags, details, context and evidence for that group there. Keep controls and neighboring cuts with their acquisition. The view’s `initial` stays outside these groups. A scope can use `openings` to map view IDs to specific starting variants. Notes and marks still belong to the shared view.
- **Acquisitions** · To separate image sequences within a view, add an `acquisition` object to each view and variant group. It contains a unique `id` in `case/station` form, a short `label`, a `status` and an optional distinct historical `alias`. Give each group its own `initial` variant and optionally override `group`. A view’s `summary` appears in the queue. The optional `labels.subject` supplies the singular name for one queue item. Leaving acquisitions out keeps the original flat sequence.
- **Snapshot recovery** · An optional `record` path pins the source manifest for that build. A deck can supply `archives` keyed by snapshot, each with a same-directory HTML `path` and its `sha256`. Only matching deck and snapshot identities can reopen an earlier edition. Unknown revisions fail closed.
- **Image** · Stable `id`, `label`, `src`, optional `sha256` and optional `layerDigest` for its overlay. Reference images include `credit`. A variant's optional `control` names another variant in the same view. Its `overlay` is a complete labeled image. Target overlays are translucent masks registered to the exact target. Do not derive a control from sequence position.

For a multi-panel reference, add a reference variant with a distinct ID, a descriptive panel label and a `box` of `[left, top, width, height]` in original image pixels. Check the bounds against the pinned file in the source adapter. Include the complete figure with the same `src` and `credit` and no box. This preserves attribution and lets the reviewer rotate to the whole figure. Chrome magnifies that region in both layouts and in zoom. Browsers without CSS `object-view-box` show the complete image.

Verify the generated page with disposable state and the owner's browser harness. Include unavailable evidence, the longest labels, regenerated links, keyboard navigation, overlay alignment, control identity, zoom, persistence and failed storage.
