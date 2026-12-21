---
name: build-review-deck
description: Build or update an offline image comparison, visual QA report or review workspace in med-assets. Use the shared Focal and Pair deck for variants, references, targets and review notes. Use the owning product workflow for live Workbench features, narrative slides or clinical rulings.
---

# Build a review deck

Use the [deck glossary](GLOSSARY.md) for naming, the [accepted design](DESIGN.md) for layout and interactions, and the [renderer guide](../../../packages/review-deck/README.md) for build commands and input fields. Keep campaign-specific decisions in the evidence owner. Reuse the renderer, keyboard controls and link handling unchanged across reports.

1. Identify the actual comparison question, the reviewer, and the source of each image, label and limit. Check the owner's replay and retention rules before replacing an existing page. Reuse its deck ID and address for saved notes.
2. For a new deck, run `node packages/review-deck/scaffold.mjs .artifacts/NEW-DIRECTORY` from the repository root with Node 24. Choose a fresh path. Replace the synthetic example with the reviewed evidence. For generated cohorts, map checked inputs in an owner adapter and call `writeDeck`.
3. Assign durable view and image IDs. Declare comparison controls explicitly. Identify missing evidence in place. Keep each credit, limit and overlay with its source. Preserve original media and local-only boundaries.
4. Build and open the resulting HTML. Verify the actual selection, not just the count. Try both layouts, independent variant changes, a copied link after reload and one meaningful failure. Check the smallest intended window, keyboard access and the notes path with disposable state. Run the owner checks and [repository gates](../../../docs/WORKFLOW.md#verification) for source changes.
5. Hand off the working path, tested revision, coverage and unresolved limits. A local mark or note never authorizes acceptance or release.
