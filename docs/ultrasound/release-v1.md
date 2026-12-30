# Ultrasound Anatomy v1.0 · December 25, 2026

[GitHub Pages](https://qianyizhang.github.io/med-assets/) · [Current Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery) · [Promotion review](https://github.com/qianyizhang/med-assets/pull/323)

The desktop lesson covers anatomy orientation, landmark identification and probe-to-plane practice. All 123 stops across nine regions remain available. **Prototype** links to the 18 [known visibility limitations](README.md#known-issues-and-the-v11-target). This release has engineering and teaching checks only. It carries no clinical sign-off.

## Pages delivery

[Actions builds Guides from main](../../sites/workbench/delivery/README.md#github-pages-from-main). Use the deployment run and inventory digest to identify the published build. The branch commits and revert instructions below describe the earlier publication workflow. The last branch build is retained as `pages-public-v1-3aec8ea5`.

## Simplified Chinese on Pages

[Open 超声解剖](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open in English](https://qianyizhang.github.io/med-assets/?lang=en)

[Pages build 3aec8ea5](https://github.com/qianyizhang/med-assets/commit/3aec8ea5b68b51819a3c87467f6757f3543f5389) localizes the same 44 guides, 123 stops and 18 limitations. Change language in the header to keep the current stop. Search for a structure in either language. English terms remain available on hover. Reference descriptions include a Chinese translation alongside the source title. Original credits, licenses and labels embedded in images remain intact.

The 59 files total 69,834,493 bytes. Inventory SHA-256 is `dfdac3f80aa37544468343eff442fce640e71a3f4a51ffe68415291b44eb6e48`. Only the application script, entry HTML and inventory changed. To restore the previous Pages build, revert this Pages commit. The original v1.0 tag and Gallery build 18 remain independent.

## Pages loading update

[Pages build c3a494a2](https://github.com/qianyizhang/med-assets/commit/c3a494a213938aada168dc959e4e8af8eecb50aa) adds progress, project links, English and Chinese controls, and navigation for smaller screens. The 59 files total 69,782,240 bytes. Inventory SHA-256 is `86a0ce0301a48fc07f37b0b2a8f05aae187f67aff26fdabf190c4c54264c7176`. Revert this commit to return to `b74a0102`. Gallery and the original source tag remain at the launch version.

Progress covers the compressed scan files for the current selection. It counts each required pack once, labels verified app cache hits separately and switches to preparation while the viewer verifies and decodes the scan. The meter excludes the viewer, catalog and comparison images. The [project index](https://qianyizhang.github.io/) and Guides share the `lang` preference. Use `?lang=zh` or `?lang=en` for a specific visit. That earlier build still used English lesson text and anatomical labels.

### Previous Pages package

[Pages build b74a0102](https://github.com/qianyizhang/med-assets/commit/b74a01027eefd63c07a4c78f484b1e5f2435a17a) shows a loading screen until the first scan opens. The stylesheet now travels inside the HTML. That package had 59 files (69,770,787 bytes) and inventory SHA-256 `4f6737c58c8595bdc846022ce39cded6fff8bcde13bddf8233a834ea1814a615`. The study index, all 24 packs, 29 comparison files, viewer module and notices match the original release. Revert this Pages commit to restore the launch package. Gallery remains on build 18.

## Original release identity

The source tag is `ultrasound-anatomy-v1.0`. Both hosts launched with the same 60-file Guides package (69,762,987 bytes). Verify `inventory.json` against SHA-256 `f6536d21877a76fc391f28ac17e8b984af6fd981d1bddab22ec83bf98d20faee` before checking the other 59 files against that inventory.

The only change to the reviewed package was to append the previous player's model notices to `assets/three-LICENSE.txt` and regenerate the inventory. All 23 clinical originals and six stamped AI illustrations match the [reviewed selection](v1-reference-selection.json). Private studies, Scanner and the development archive stay local.

## Recovery

- **Pages** launched Guides at the project root in [f9ce1218](https://github.com/qianyizhang/med-assets/commit/f9ce12184d1208491688eeb9a76de1ce84c99788). [Echo Atlas](https://github.com/qianyizhang/med-assets/tree/27612d5e/sites/echo-atlas) moved to its own directory. Reverting that Pages commit restores the prior Atlas root at `733675fe`.
- **Gallery** serves Guides under `/guides/`. The [publication record](../../sites/anatomy-gallery/snapshot-reference.json) pins the Site version, Worker, manifest and Object Library backup for build 18 in `guidesV10Publication`. Follow the [recovery instructions](../../sites/anatomy-gallery/README.md#restore-and-build-locally) and verify the manifest before reuse. For an independent rollback, restore the saved version in `previousGalleryPublication` (build 16, Gallery 0.3.0). Skip temporary staging build 17.

## Launch checks

- **Storage and rollback** · Gallery reused 1,137 objects and added 152 missing objects (129,355,464 bytes). All 1,289 passed readback. A fresh download of the 1,082,572,800-byte Object Library archive passed SHA-256, unpacking, manifest verification and byte comparison of all 60 Guides files. Build 18 preserved the snapshot, presentation and environment revision. The temporary staging probe returned 404 with the original credential.
- **Hosted files** · All 60 Pages responses matched their files. Gallery returned 59 unchanged files and inserted one 1,114-byte platform script into the HTML. Removing that insertion recovered the approved bytes. The stored HTML was unchanged.
- **Live Chrome** · Checked a rendered scan, the 18 issue links, AI illustration and credits on both hosts. Checked Echo Atlas frame playback and return on Pages. Gallery checks covered the Use Cases link, slashless redirect with query and fragment, return navigation, seven retired bookmarks and rejection of the old player. The first Gallery link check timed out during cutover. Fresh sessions reached the lesson. The Gallery shell requests a missing favicon.
- **Local checks** · The release source passed offline and payload verification (304 Python tests, nine Gallery Node suites and 1,960 LFS files). AssetKit passed 224 tests with one archived liver geometry replay skipped. The local Worker and browser rehearsal also covered missing-pack recovery, 159 Library exports and 184 resource routes. WebKit was tested during candidate review. Native Safari and Firefox remain unverified.
