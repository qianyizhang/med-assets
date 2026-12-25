# Ultrasound Anatomy v1.0 · December 25, 2026

[GitHub Pages](https://qianyizhang.github.io/med-assets/) · [Gallery 0.4.0](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery) · [Promotion review](https://github.com/qianyizhang/med-assets/pull/323)

The desktop lesson covers anatomy orientation, landmark identification and probe-to-plane practice. All 123 stops across nine regions remain available. **Prototype** links to the 18 [known visibility limitations](README.md#known-issues-and-the-v11-target). This release has engineering and teaching checks only. It carries no clinical sign-off.

## Release identity

The source tag is `ultrasound-anatomy-v1.0`. The two hosts use the same 60-file Guides package (69,762,987 bytes). Verify `inventory.json` against SHA-256 `f6536d21877a76fc391f28ac17e8b984af6fd981d1bddab22ec83bf98d20faee` before checking the other 59 files against that inventory.

The only change to the reviewed package was to append the previous player's model notices to `assets/three-LICENSE.txt` and regenerate the inventory. All 23 clinical originals and six stamped AI illustrations match the [reviewed selection](v1-reference-selection.json). Private studies, Scanner and the development archive stay local.

## Recovery

- **Pages** serves Guides at the project root from [f9ce1218](https://github.com/qianyizhang/med-assets/commit/f9ce12184d1208491688eeb9a76de1ce84c99788). [Echo Atlas](https://qianyizhang.github.io/med-assets/echo-atlas/) moved to its own directory. Reverting that Pages commit restores the prior Atlas root at `733675fe`.
- **Gallery** serves Guides under `/guides/`. The [publication record](../../sites/anatomy-gallery/snapshot-reference.json) pins the Site version, Worker, manifest and Object Library backup in `livePublication`. Follow the [recovery instructions](../../sites/anatomy-gallery/README.md#restore-and-build-locally) and verify the manifest before reuse. For an independent rollback, restore the saved version in `previousGalleryPublication` (build 16, Gallery 0.3.0). Skip temporary staging build 17.
