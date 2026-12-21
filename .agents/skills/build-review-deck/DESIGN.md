# Offline review deck design

Accepted 16 December 2026 after Round 3. Use this contract for visual comparisons built with [build-review-deck](SKILL.md). The [glossary](GLOSSARY.md) defines the terms. The [renderer package](../../../packages/review-deck/README.md) owns the implementation and input format. The Workbench owns its live application and formal review actions.

## Workspace

Keep the comparison visible while the reviewer navigates, checks evidence and records a note. Use charcoal surfaces, dark image mats, original image proportions, explicit labels and visible keyboard focus.

- **Left · Queue** shows thumbnails, scope, search, status, progress within the current list and private exports.
- **Center · Comparison stage** keeps the view title and question beside the evidence. Offer both layouts. **Focal** emphasizes the primary image and keeps the reference and target close. **Pair** gives two images equal room and lets the reviewer choose what to compare.
- **Right · Inspector** keeps the immediate check, limitations and unavailable cues visible. Disclose observations, attribution and evidence on demand. Keep the note and three local marks reachable while details scroll.

Collapse the queue and inspector independently. On a fresh open, show both at 1200 px and above, only the inspector at 826–1199 px, and neither when the sides become drawers at 825 px and below. Respect explicit link choices where they fit. Reflow images to fit the space left on the stage. Preserve the view and selected variants across layout changes.

## Panel behavior

- A deck can group several acquisitions under one view. Show the acquisition selector below the question when there is a choice. Switch its image sequence, clinical sources, target, controls, limits and findings together. Scope the sliders to the selected acquisition. Summarize their status in the queue. Keep private notes and marks on the shared view.

- Indicate stage keyboard focus on the active panel header. Keep the focus ring on individual controls. Give each multi-image sequence its own position, arrows and slider. The primary position counter opens the named variant menu. In Pair, choose the comparison in the second header and align side-by-side image areas even when only one side has a slider. Rotating a reference leaves the selected primary variant in place.
- Update the image, caption, ID and address together. Keep the ID separate from the sequence position. Clicking the ID copies a scoped reference with the image hash and any visible layer hash recorded at build time.
- Start each new view without overlays. Apply labels only to their associated images. Keep the primary image and matched control synchronized. Let the target overlay change independently. Keep local layer controls in their panel headers. Place the shared overlay and swap actions below the images.
- Show why a target is unavailable and omit its image controls. Offer a comparison swap only for an explicitly paired control.

## Keyboard

| Keys | Action |
| --- | --- |
| A / Shift A | Next or previous acquisition within the current view. |
| S / C / T | Focus the primary, reference or target panel. |
| ↑ / ↓ | Rotate variants in the active panel. |
| ← / → | Move between views in the queue. |
| O / Shift O | Toggle all available overlays or only the active panel’s overlay, respecting linked controls. |
| Hold Space | Swap the primary image and control in place. Restore the prior selection on release or loss of focus. |
| [ / ] | Toggle the queue or inspector independently. |
| F | Hide both sides or restore the prior arrangement. |
| N | Focus the note. |
| 1 / 2 / 3 | Toggle Reviewed, Flagged or Revisit. |
| ? | Show shortcuts and the option to disable them. |
| Escape | Close a dialog or return focus to the stage. |

Keep native keyboard behavior in form controls. Space activates a focused button. Typing in a note must never trigger a review action.

## Reopening and sharing

**Copy link** preserves the deck snapshot, view, acquisition when present, scope, layout, selected images, comparison, overlays, active panel and side panels. View and acquisition changes use browser history. Image steps replace the current entry. Leave notes, status filters, search and zoom out of shared links. A temporary Space swap leaves the address bar unchanged.

Legacy `#view-id` links open the view under All views. An earlier snapshot may open its exact pinned archive. Show an error for unavailable snapshots, mismatched acquisitions and unknown image selections. Recipients need access to the same checkout and evidence.

## Private triage

Keep notes and marks separate, scoped to the deck and view. They issue no rulings. Expose local save failures and keep pending edits and deletions available for export until the page closes. Preserve the selection when recovering from a copy failure.
