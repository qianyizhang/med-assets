# Offline review decks

Use the [repo skill](../../.agents/skills/build-review-deck/SKILL.md) for a new report. The skill owns the [deck glossary](../../.agents/skills/build-review-deck/GLOSSARY.md) and [accepted design](../../.agents/skills/build-review-deck/DESIGN.md). This package implements those choices for all generated decks.

Run with Node 24 from the repository root. No package install, server, CDN or browser framework is needed.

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
