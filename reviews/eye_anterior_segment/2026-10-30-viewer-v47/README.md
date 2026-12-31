# Eye anterior-segment inspection (#99)

A bounded exact-source consumer recipe for the v47 gallery. The isolated r03
editorial cutaway gains whole/cutaway selection, shared camera/zoom, bilingual
limitations and guarded failure/retry. Whole mode is a seven-component study,
not a complete eye. No geometry, materials, model manifest or review gate is
changed; the separate whole-body `draft_eyes` entry remains unchanged.

The v47 study was incorporated into Site v50. [PR #213’s original directory](https://github.com/qianyizhang/med-assets/tree/dd84cbe5882bbeafffbc74e2cf53f92fe29d19ae/gallery/eye-inspection/r01)
retains both HTML templates and their historical helpers. The templates depended
on the Site runtime. The [viewer fixture](https://github.com/qianyizhang/med-assets/tree/584542cff0c4233b81031587bdd36ea1bd059d14/tests/viewer)
and its runner are archived at that revision.

## Model delivery

The unchanged immutable manifest serves whole r01 only when selected. Cutaway
uses the exact same-origin path in the [bound record](https://github.com/qianyizhang/med-assets/blob/584542cff0c4233b81031587bdd36ea1bd059d14/tests/eye_inspection/fixtures/record.json); an authorized delivery must
separately supply its existing 6,139,756-byte gzip (SHA-256
`d57b6728b35179c85a6b22019566db5890e8f50ee386d96e987846a8e6939a84`).
Decoded r03 is 12,061,144 bytes, SHA-256
`1fe679f0f2386f2f19cf5c8ffebaffa0bc6ec0d9bd4fd0f97bd32bdc873905c1`.
No model or duplicate image payload is retained by this recipe.

## Historical checks and limits

The archived runner tested camera and zoom retention, lazy switching, retry
and disabled controls with synthetic transport and parser doubles. Its optional
whole-model check required the exact gzip and covered transport, GLB and camera
identity for r01 only. A missing or incorrect fixture failed the check.

Site integration separately passed 68 Node checks, six DOM suites and a build;
repository offline checks remain a separate gate. Actual browser rendering,
orbit, layout, keyboard/AT, runtime performance and anatomical/clinical approval
remain unverified. Historical r01 static evidence is not a fresh r03 rendering:
[retained multiview](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/reviews/eye_anterior_segment/2026-10-23-hra-v1.3-r01/display/final-multiview.webp).
