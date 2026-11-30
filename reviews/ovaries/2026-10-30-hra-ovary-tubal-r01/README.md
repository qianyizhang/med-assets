# Ovary–tubal context: source-preserving teaching candidate

Related backlog: #150, `draft_ovaries`. This additive candidate makes a coarse
source-native ovary/fimbrial relationship available where the retained schematic
shows isolated exteriors. It preserves the original draft and does not claim to
repair its geometry or reproduce follicles.

Status: independent static build review passed at
`fae5c9d5dde97f7c516e2c26038321d9da141f98`; draft delivery prepared.
Current main and open issue/PR searches found no overlapping ovary/tubal work at
branch creation. The earlier independent targeted-source preflight passed after
inspection of exact overview and both native source-side witnesses. That preflight
was followed by independent review of this new combined export and sheet.

Acceptance for this bounded candidate:

- All ten source meshes, names, hierarchy, native transforms, materials and complete
  BIN payloads survive into one usable GLB; exact licensed originals remain available.
- Native overview and both acquired side views show the ovary–fimbrial relationship
  without clipping the arch tops. Source-labelled L/R, gaps and cut ends remain explicit.
- English/Chinese teaching labels bind to source-named visible surfaces; the old
  schematic comparison states different models and independent views/scales.
- Replay, actual clean reimport and relevant integrity/composition checks pass;
  independent visual review is recorded separately before public delivery.

The candidate is `465a44b18df91ece95a236372a8cbe3e1a0de0207525955290e6b0fa519195d1`
(681,552 bytes). The [build receipt](../../../models/ovaries/exports/hra-ovary-tubal-r01/ovary-tubal-context.build.json)
records exact recovery of original arrays and BIN chunks. A second build is byte-identical.
[reimport-render.json](reimport-render.json) compares all world triangle data,
corner normals, matrices, parents, names and materials after factory-reset imports
in Blender 4.3.2. All three source/export render pairs have identical RGB pixels.
The [composition receipt](composition.json) binds all panels and four leaders;
8,896,900 panel pixels outside editorial overlays remain exact.

The narrower preflight detail views clipped arch tops. This build frames the complete
five-mesh side subset instead: minimum detail margin 136.38 pixels, overview 136.71
pixels. Teaching overview trims only empty background and retains 84.67 pixels
above/below the full geometry. Camera and lighting match within each source/export
pair. The old schematic uses independent views/scales, explicitly labelled.

Author inspected actual combined-export overview, both details, teaching,
Original/Updated and grayscale sheets. The relevant arches/end relationships remain
inside frame; number/name cues work without color. The independent reviewer verified
all 46 private bundle identities, inspected teaching, Original/Updated and matched
detail pixels, and independently ran exact source/BIN recovery against the delivered
GLB. No blocking finding remained. The preflight framing defect was fixed in this
build; no additional geometry or presentation revision was needed. This pass covers
static source-preserving teaching only. Native source colors are retained; no
tissue-color validity is claimed.

Scoped controls: nine synthetic builder failure tests passed; actual byte-identical
replay, source identity checks, clean reimport and pixel/leader binding checks passed.
Authored-file whitespace and local Markdown links pass. An unrestricted whitespace
check reports upstream CRLF/trailing tabs in exact vendored CSV/YAML originals;
those source bytes are intentionally retained, not normalized. The full repository
offline gate and terminal CI results are recorded with draft PR delivery.
Browser runtime and anatomy/clinical approval remain unverified. No added ligaments,
mesovarium, uterus, follicle detail, attachment, continuous lumen or motion is claimed.

Evidence: [teaching](../../../lessons/ovary-tubal-context/teaching.png),
[Original/Updated](../../../lessons/ovary-tubal-context/original-updated.png),
[matched overview](https://med-assets-model-survey.landy123007.chatgpt.site/assets/6bb149bcaf376fbf88a03582b6b2e3f50465681d2616f2c9c5832097a53ea645/matched-overview.png),
[matched source R](https://med-assets-model-survey.landy123007.chatgpt.site/assets/107b9c2b8c2a6c71378fc758c3482f2d5b546a0c62c9bd23642ac1fe4410c7ae/matched-detail-R.png),
[matched source L](https://med-assets-model-survey.landy123007.chatgpt.site/assets/12cd4d2e3e2f8e56c802420b1020a63f62a2a4f67e03df6eb427243a00422506/matched-detail-L.png),
[grayscale](screenshots/teaching-grayscale.png).

This is a bounded package receipt, not a historical foundation-v1 record or a
promotion of its separate anatomy/runtime gates.

## Restore archived figures

From the repository root, run `uv run python transport/tools/restore_collection.py historical-reviews-2026-01` to restore the archived figures to their original paths. The [archive catalog](../../../transport/collection-archives.json) pins the ZIP and its member manifest.
