# Ultrasound Anatomy v1.0

[中文版](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open Guides on GitHub Pages](https://qianyizhang.github.io/med-assets/) · [Open Guides in Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery) · [Release and recovery](release-v1.md)

Use [Guides](../../sites/workbench/guides/README.md) to teach and [Scanner](../../sites/workbench/README.md) to inspect the same private regional study. See [probe controls](../../sites/workbench/guides/README.md#control-the-scene) and [acquisition terms](../../GLOSSARY.md#ultrasound-acquisition). Both players use regional format v2. The product version, the file format and Gallery’s published version have independent lifecycles.

The [selection](../../packages/ultrasound-runtime/regional/guided-studies.json) pins the cardiac study, renderer, filling companion, reference records and ordered guide catalog. It covers nine regions, 44 guides and 123 stops using 116 standard presets. Only Scanner exposes the four experimental controls. The prior combined study differed at 13 fetal images and the two outflow paths. It has no role in daily startup or regional recovery.

Use the [Protocol View benchmark](protocol-benchmark.md) for local scan comparisons. Its complete rubrics, clinical bindings, generated targets and historical ratings have their own private recovery package. Preserve it alongside the player recovery ZIP.

## Delivery strategy

**One Ultrasound Guides release, two delivery targets.** Keep the same approved study, renderer, guide catalog, controls, comparison selection and limitations on both. Gallery publication uses Gallery Site R2. Pages publication is self-contained. Serve all required resources as relative static files under the project path. Git LFS may supply build inputs. The browser requires neither Git LFS, Gallery, Object Library nor Vercel Blob.

Consider [mirror publication](../../transport/README.md#public-distribution-mirror) only for a demonstrated routing benefit. Test the affected networks first and keep the static path available. Budget zero mandatory Blob bytes, 80 MB for the distribution and 12 MB for the opening scan, measured in decimal MB. Treat the size budgets as investigation thresholds while the selection evolves.

[GitHub Pages](../../sites/workbench/delivery/README.md#github-pages-from-main) rebuilds the player from `main` and the pinned public study. Check the PR build before merging. Gallery release timing is independent.

Use the [local packaging and rehearsal SDK](../../sites/workbench/delivery/README.md) to measure candidates. Use `--media selected` for the hosting-independent candidate. All other profiles contain private review metadata and stay on loopback. Record the full inventory digest before promotion.

## Public release scope

Ultrasound Anatomy v1.0 is a desktop-first teaching release. [PR #323](https://github.com/qianyizhang/med-assets/pull/323) promoted the selection. Gallery 0.4.0 and Pages share the same teaching selection. The [Pages localization](release-v1.md#simplified-chinese-on-pages) covers lessons, structure names, practice prompts and known limitations. Gallery keeps its original launch player. The private installation retains the full comparison set. Future changes follow the [promotion process](../adr/0008-promote-ultrasound-guides-by-pr.md).

- **Teaching.** Cover orientation, landmark identification and probe-to-plane practice across nine regions. Keep supported sweeps and phase comparisons. Use authored prompts for every stop. Teach pathological examples as anatomical variations. Exclude measurement, diagnosis and flow assessment. Fix bounded visibility problems and defer major remodeling. Review all stops in the [private deck](../../sites/workbench/guides/README.md#review-every-stop-privately). State each relevant limit at the point of use.
- **Selection.** Review the exact saved planes and sweep stations. A second reviewer checks visibility and misleading cues. Record the maintainer’s decision on exceptions in the promotion PR. Keep all 123 stops for anatomy practice. The maintainer accepted all 18 documented visibility limits for anatomy and probe practice. Record any new concern against the exact plane and learner task.
- **References.** Offer a clearly labeled AI illustration where it clarifies anatomy, independently of clinical availability. Keep the provider banner and identify it as generated in both the panel and enlarged comparison. Use only individually reviewed, cleared images. Show the tissue slice when no suitable comparison is available. Verify public eligibility for all included assets and exclude private inputs, review metadata and exploratory controls.
- **Cutover.** Prepare the public build after teaching review and selection clearance. Review measured delivery and rollback before authorizing publication. Keep Scanner and Development local. Earlier learner pages should explain the retirement and link to Guides or the Library. Retire old data and frame requests. Rehearse public routes, recovery and rollback before publishing.

## Teaching freeze

The released lesson retains the study, rendering, probe paths and valve states from `811eb05f`. Three independent agent reviewers inspected the 123 saved stops and available neighboring cuts. Of ten prompts that asked for an unclear landmark, three concerned existing issues and seven exposed additional visibility limits. We narrowed all ten prompts, clarified 39 others and kept 74 unchanged. All 363 scan and tissue pairs matched the earlier capture after the edits. This review covers appearance and teaching scope only. See the [release record](release-v1.md) for delivery checks. There is no clinical sign-off.

The [v1.0 reference list](v1-reference-selection.json) pairs each permitted comparison with an exact route, preset and file digest under the frozen [selection](../../packages/ultrasound-runtime/regional/guided-studies.json). A missing role, different digest or different stop gives no permission to reuse an image. Keep the tissue slice available throughout. The selected build enforces this list. The installed private player retains the local comparisons.

| Released comparison | Files | Stops |
| --- | ---: | ---: |
| Clinical | 23 | 25 |
| Stamped AI illustration | 6 | 6 |
| Both options | | 2 |
| Anatomy only | | 94 |

The private review records cover 89 clinical bindings, 16 illustrations and 25 conditioning links. Keep files local for restricted terms, weak teaching fit, conflicting source information or unresolved distribution requirements. The candidate list excludes every local-only clinical file. Hold the remaining illustrations where their details could mislead or their source evidence is incomplete. The expanded comparison includes credits, changes, licenses and attribution for conditioning sources. Four stops open directly on the AI illustration. The two stops with both options open on Clinical. Keep the generation banner. A clinical scan and an illustration are independent examples.

## Known issues and the v1.1 target

The v1.0 baseline is **18 affected presets across 123 stops**. The independent pass added seven to the original 11. Keep the full teaching set. Select **Prototype** under Ultrasound to inspect the list in Guides. The [issue list](../../sites/workbench/guides/known-issues.json) also drives the private deck’s **Known issues** queue. Image exclusions and wording edits are separate from this count.

For v1.1, aim for fewer than 11 affected presets with the same coverage. Edit the entry keyed by the exact preset ID. Keep the short learner explanation in `summary` and the visual check in `retest`. Compare the saved plane and neighboring cuts before and after the fix. Remove an entry only after the check passes and record the evidence in the PR. Report new and resolved issues separately. A hidden or renamed stop does not count as a fix.

## Make a change

1. Start with a fresh [restore](../../sites/workbench/README.md#prepare-a-guided-study) from the selected private package. Preserve the original archive and digest. Use Scanner’s explicit study override for a new acquisition. Keep exploratory views outside the [authored guide catalog](../../sites/workbench/guides/guides.js).
2. Name the learner action, expected landmark, failure case and acceptable difference before comparing. Hold the study, pose, seed, display window, console and phase fixed unless one of them is the variable under test. Keep visible limitations beside matched views. Follow [asset qualification](refinement-spec.md#qualification-and-acceptance) for changed anatomy.
3. Run the [repository gates](../WORKFLOW.md#verification) and [paired player checks](../../sites/workbench/README.md#check-both-launchers). A changed selection requires a deliberate pin update. Test missing or changed bytes. Check representative saved planes and the ordered 49-frame heart and 41-frame pelvis sequences. Inspect motion and anatomical fit separately from hash agreement.
4. Submit changes through the [promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md). Include the previous and proposed digests, scoped results, one reusable lesson, unresolved limits and only permitted evidence. Keep restricted reference images and private marks local. Build and restore a new private package before switching installations.

## Decision register

| Topic | Disposition | What would change it |
| --- | --- | --- |
| Teaching selection | Promoted in PR #323 with 18 documented limitations. | Compare the same stops and neighboring cuts for v1.1. |
| RV inflow | The replacement matches the checked image with 85/85 ventricular and 16/16 tricuspid paths clear. The obstructed control remains separate. | Keep the current angle for orientation. Recheck valve visibility before retiring the limitation. The earlier hold applies to its original acquisition. |
| Motion and measurements | Authored probe paths and discrete valve states. Continuous cardiac motion, flow and measurement qualification remain outside scope. | A new task needs independent evidence and acceptance criteria. |
| Reference media | 83 local clinical files cover 89 primary bindings. Three mismatches and four further stop-specific comparisons are withheld. The private installation adds 16 optional, stamped AI illustrations for breast, axilla and late pregnancy. | Recheck the exact files against the candidate list and attribution records before publication. |
| Previous playback | The [frozen local snapshot](../../sites/workbench/README.md#development) owns old scans, Worked visits and coverage results. Gallery keeps exact [Library exports](../../sites/anatomy-gallery/README.md#ultrasound-anatomy). | Reopen only a named task that warrants a new acquisition. Historical deferred counts are not a release checklist. |
| Recovery | The verified installation and private recovery ZIP are on the same machine. | An independently verified second copy is needed for protection against loss of this machine. |

The [asset map](asset-map.md) and [decision ledger](../../records/campaigns/ultrasound-refinement/README.md) identify evidence retained for older acquisitions. The [Library record](../../reviews/ultrasound/README.md) preserves exact exports and assessment bindings independently of historical assembly. Keep the evaluated source and decisions while those readers remain. The regional player starts and restores without those archives.
