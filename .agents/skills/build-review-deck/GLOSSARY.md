# Review deck glossary

These terms apply to [offline review decks](DESIGN.md). Use **deck view** when the surrounding text also discusses a [Gallery view](../../../GLOSSARY.md#gallery-presentation) or an [ultrasound protocol view](../../../GLOSSARY.md#ultrasound-acquisition).

| Term | Meaning |
| --- | --- |
| Deck | The complete collection of review subjects and their evidence. |
| View | One review subject with a stable ID, a question and the images needed to judge it. A Slice 3 view corresponds to a protocol view. |
| Panel | A place on the comparison stage for an image in a particular role, such as Simulation or Clinical. Its role can stay the same as the image changes. |
| Variant | One selectable image in a panel’s sequence. Its ID identifies the choice within the view. Its position tells the reviewer where they are in the sequence. |
| Variant reference | A copyable image reference with the view ID, panel role, variant ID, link and image hash. It includes the layer hash when labels are visible. The ID stays the same as the sequence changes. |
| Overlay | An optional layer tied to a particular image. In Slice 3 this can be a labeled scan or a registered target mask. |
| Inspector | The area for what to check, limitations, supporting details, private notes and triage marks. |
| Triage mark | A private status saved locally for one deck and view. Use **Reviewed**, **Flagged** or **Revisit** to organize the queue. A mark creates neither a saved Gallery review nor a Workbench qualification decision. Avoid **Pass**, **Issue**, **Hold** and **ruling** as deck status labels. |
| Queue | The ordered list of views available after applying the current scope, search and status filter. |
| Teaching review | A question-led comparison of a reference example with a current learner view, linked by view ID to the evidence deck. |
| Teaching severity | The [impact of a flagged image](DESIGN.md#teaching-review) on its named task. This judgment is separate from cause confidence, repair effort, private marks and qualification. |
| Locator | An optional visual hint on one image. It identifies an approximate area and supplies no measured boundary. |
| Control | A variant explicitly paired with the selected image. The pair shares its overlay setting. Hold Space to swap the two when shortcuts are enabled. **Identical file** means the paired images have the same bytes. |
| Reference | An image supplied as comparison evidence, with its own credit and limits. |
| Target | An image showing the intended result or spatial relationship. Its stated limits determine what it can support. |
| Focal | A layout that emphasizes the primary image and keeps the reference and target alongside it. |
| Pair | A layout that gives equal space to the primary image and a selected control, reference or target. |

In the Slice 3 **ICA plaque · transverse** view, **Simulation** is a panel and **Coarse wall** is a variant. To report a problem, copy the image ID. The resulting reference includes the view ID and `simulation#wall`, so the recipient can identify the image even if its position changes.
