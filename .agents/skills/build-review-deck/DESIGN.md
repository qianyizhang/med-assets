# Offline review deck design

The comparison workspace was accepted on 16 December 2026. The teaching review follows the 28 December review of 18 Guides stops. Use this contract with [build-review-deck](SKILL.md). The [glossary](GLOSSARY.md) defines the terms. The [renderer package](../../../packages/review-deck/README.md) owns the implementation and input format. For ultrasound, keep the [live Workbench](../../../sites/workbench/README.md), [scoped rating](../../../docs/ultrasound/protocol-benchmark.md#rate-a-new-capture) and [promotion decision](../../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) separate.

## Teaching review

Use the [teaching scaffold](../../../packages/review-deck/README.md#teaching-review) when a reader needs to decide whether a saved view teaches its stated task. Open on a question a learner can answer by pointing or tracing. Show a good example on the left and the **current saved image** on the right at comparable prominence. Start without labels. Let the reader enlarge either image, reveal approximate locators and inspect the matching tissue map or other overlay. Keep the current image one selection away when browsing trials.

1. **Show the intended relationship.** Point out what to look for in everyday terms. Prefer an acquired example with the correct landmark and orientation. State differences in subject, plane, scale, side or phase. Inspect an illustration before using it and label its origin on screen. An AI illustration can explain the intended shape. It cannot establish anatomy, clinical support or a score. Disclose a missing comparison rather than inventing one.
2. **Name the failure and consequence.** Say what remains recognizable, what is lost and what someone could mistakenly identify. Rate the saved view against that task at teaching size. Use **Misleading** for a plausible wrong identification or relationship, **Unusable** when the task cannot be demonstrated, and **Limited** when part of the action remains reliable. Prefer Misleading when both apply. Reserve these levels for flagged views. Explain what supports the rating without claiming observed learner behavior.
3. **Separate observation from explanation.** State the proposed cause, confidence, discriminating comparison and result. Include negative evidence. If untested, say so. Keep test settings with each variant. For example, recovering a rim by moving a crop says nothing about the contrast of the anatomy inside. Give a visible recheck that would change the decision.
4. **Preserve the comparison.** The queue filters by teaching severity. Use stable view links into the evidence deck for independent images, controls, sources, inspection, notes and private marks. Keep credit and scope beside the selected example. A target or fixed map must name its own frame. Switching trials must never relabel that fixed image as the trial's map.
5. **Check form and orientation.** Show the surrounding field for a close-up, the adjacent view that challenges continuity and the most convincing failure. Keep the original accessible even when no trial survives. Record how well the shape and contents make sense, which landmarks still orient the reader and the owner's pending or stated decision separately from blinded recognition. For regional scans use the [visual procedure](../../../docs/ultrasound/protocol-benchmark.md#review-form-and-orientation).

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
