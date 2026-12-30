# Dental teaching plan

- **Status** · Deferred as of 2026-11-06. Resume one bounded outcome on request. [#217](https://github.com/qianyizhang/med-assets/issues/217) · [#228](https://github.com/qianyizhang/med-assets/issues/228).
- **Asset work** · Preserve the [prepared-specimen comparison sheet](../../lessons/dental-layer-controls/README.md) and [arch identification](../../lessons/arch-identification/README.md). The [FDI36 experiment](../../experiments/dental/fdi36-surface-cleanup/README.md) remains outside the accepted intact baseline.
- **Whole-mouth checkpoint** · 28 BP3D exteriors and two shared gingiva surfaces in the native frame, with source → FDI mapping and contact review. Missing adult slots, primary teeth and other families need separate evidence.

| Outcome | Smallest deliverable | Prerequisite |
| --- | --- | --- |
| Caries → restoration | One modular adult molar with intact, localized lesion, illustrative preparation and separately editable restoration states. Matched views of each state. | Licensed, sufficiently detailed intact baseline. Referenced lesion site/extent and preparation state. |
| Cleaning explanation | One qualified tooth/gingival segment with independent deposits and a generic dimensioned tool. Separately selectable components. | Source-qualified tissue context, deposit/site references and one explicit teaching target. BP3D baseline is limited to schematic use. |

## Acceptance

| Gate | Evidence |
| --- | --- |
| Source | Version, license, hashes, units, native relationships, preparation state, measured and authored features. Missing access, rights or morphology blocks the outcome. |
| Editable model | Common frame, named parts and exclusions, independent edit targets and preserved unaffected shape. Reuse suitable instruments. |
| Review | Clean reimport, matched overview/detail, isolation and reset, and sampled clearance. Sampling establishes only sampled states. |
| Delivery | [Component contract](README.md) and [set/condition review](set-review.md). Preserve source, masters, licenses, applicable failed trials and evidence. Keep technical, visual, dental/anatomical, runtime and publication decisions independent. |

## Retired film studies · 2026-12-30

The [shot studies](https://github.com/qianyizhang/med-assets/tree/27612d5e/lessons/dental-animation)
tested how to separate prepared specimen layers and illustrate treatment stages.
The FDI31 reset preserved all four source meshes. The cleaning and restoration
storyboards remained schematic. The [Image 2.6 study](https://github.com/qianyizhang/med-assets/tree/27612d5e/experiments/dental-image26)
tested five narrated stories. Technical replay did not establish anatomical
or procedural accuracy. Film production is outside the maintained asset scope.

Keep private media under the ignored `.artifacts/recovery-cache/` directory.
Use the linked historical checkout for replay in a fresh private directory.
Keep the scripts, attribution and input checksums at that revision.

| Material | Private recovery copy | Verification |
| --- | --- | --- |
| 16 GIFs and narration | `dental-image26-inputs-06bfb80.zip` · 36,488,692 bytes | SHA-256 `ffca11fb6520963db292433187e4383fa8d27d777d0a35a18a5327bed6c48c3e` · [17 member hashes](https://github.com/qianyizhang/med-assets/blob/27612d5e/experiments/dental-image26/input-sha256.txt) |
| Six films and subtitles | [Teaching backup](../../transport/README.md#restore-an-archived-collection) · subset `dental-image26` | Use the pinned ZIP and member identities. Keep the upload exclusions. |
| Three treatments and comparison | `private/dental-video-treatments-358521d5.zip` · 25,223,189 bytes | SHA-256 `1280ed007b6008f2816fab4d52649964f2a53b5e11b59c1f8df3cd232226c5d7` · [41 files and replay instructions](https://github.com/qianyizhang/med-assets/blob/27612d5e/experiments/dental-video-treatments/README.md) |
