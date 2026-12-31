# Ultrasound Anatomy v1.0.1

[The patch](release-v1.0.1.md) retains all 123 stops and reduces the open visibility list from 18 to 12. The right-heart identification problem remains open. Use the selected release package with this checkout.

[中文版](https://qianyizhang.github.io/med-assets/?lang=zh) · [Open Guides on GitHub Pages](https://qianyizhang.github.io/med-assets/) · [Open Guides in Gallery](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery) · [Release and recovery](release-v1.0.1.md#replay-and-rollback)

Teach orientation, landmark identification and probe-to-plane practice with [Guides](../../sites/workbench/guides/README.md). For authoring, [Scanner](../../sites/workbench/README.md#regional-scanner) opens the same private study with four extra experimental controls. Both use regional format v2. See [probe controls](../../sites/workbench/guides/README.md#control-the-scene) and [acquisition terms](../../GLOSSARY.md#ultrasound-acquisition).

The [selection](../../packages/ultrasound-runtime/regional/guided-studies.json) pins the study, renderer, filling companion, references and ordered guide catalog. Its 44 guides cover 123 stops in nine regions using 116 standard presets. The [Protocol View benchmark](protocol-benchmark.md) has a separate private recovery package. Preserve it alongside the player ZIP.

## Delivery strategy

GitHub Pages and Gallery both serve [Ultrasound Anatomy v1.0.1](release-v1.0.1.md#published-copies) in English and Simplified Chinese. [Gallery](../../sites/anatomy-gallery/README.md#include-ultrasound-guides) serves the package from Gallery Site R2. Pages uses relative static files with no runtime dependency on Git LFS, Gallery, Object Library or Vercel Blob.

[Pages CI](../../sites/workbench/delivery/README.md#github-pages-from-main) builds the player from source with the pinned public study. Review the PR build before merging. A push to `main` triggers publication. Gallery releases separately.

For a new study, build with the [packaging SDK](../../sites/workbench/delivery/README.md) and `--media selected`. Other profiles contain private metadata and stay on loopback. Record the full inventory digest and update the public input revision, digest and selection locks together in the promotion PR. Investigate distributions over 80 MB or opening scans over 12 MB (decimal). Keep mandatory Blob traffic at zero. Test the affected networks before considering an [optional mirror](../../transport/README.md#public-distribution-mirror) and retain the static path.

## Public release scope

[PR #323](https://github.com/qianyizhang/med-assets/pull/323) promoted the desktop-first lesson with all 18 documented visibility limits. Gallery 0.4.0 was the launch release. [Pages added Simplified Chinese](release-v1.md#simplified-chinese-on-pages). The product version, regional file format and Gallery release advance independently.

Use pathological examples for anatomical variation only. Diagnosis, measurement and flow assessment are outside scope. There is no clinical sign-off.

Before changing the selection, review all stops and sweep stations in the [private deck](../../sites/workbench/guides/README.md#review-every-stop-privately). Have a second reviewer check landmark visibility and misleading cues. Tie each concern to the plane and task, show its limit at the point of use and record maintainer exceptions in the [promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md). Before publication, verify rights, exclude private inputs and experimental controls, and rehearse routes, recovery and rollback.

## Teaching freeze

At the v1.0 freeze, the study, rendering, paths and valve states matched `811eb05f`. Three independent agent reviewers inspected all stops and available neighboring cuts. Ten unclear prompts exposed three known and seven additional limits. We narrowed those ten, clarified 39 and kept 74 unchanged. All 363 scan and tissue pairs matched the earlier capture. See [launch checks](release-v1.md#launch-checks) for delivery evidence.

The [reference list](v1-reference-selection.json) retains its original `candidate` label. The [release record](release-v1.md#original-release-identity) identifies what shipped. The list permits each image only for its route, preset, role and digest. Keep the tissue slice available as a fallback. Show credits, licenses, edits and conditioning sources in the expanded comparison. Identify generated images in both views and preserve the provider banner.

| Released comparison | Files | Stops |
| --- | ---: | ---: |
| Clinical | 23 | 25 |
| Stamped AI illustration | 6 | 6 |
| Both options | | 2 |
| Anatomy only | | 94 |

Four stops open on the illustration. The two with both options open on Clinical. The private review includes 25 conditioning links and additional examples. Withhold restricted files, unresolved rights or provenance, weak matches and potentially misleading illustrations.

## Known issues and the v1.1 target

The v1.0 baseline was **18 affected presets across 123 stops**. The v1.0.1 selection retains [12 open issues](../../sites/workbench/guides/known-issues.json) and preserves the [six retired retests](../../records/campaigns/ultrasound-guides-v1.0.1-retests.json). Keep the full teaching set. Select **Prototype** under Ultrasound to inspect the list in Guides. The [issue list](../../sites/workbench/guides/known-issues.json) also drives the private deck’s **Known issues** queue. Image exclusions and wording edits are separate from this count.

**Require all three conditions for v1.1.** Keep all 123 stops and their learning objectives, resolve at least eight affected presets net of new issues (at most ten remain), and demonstrate zero [misleading interpretations](../../.agents/skills/build-review-deck/DESIGN.md#teaching-review) in independent review across the selection. Report new, resolved and remaining presets separately. Count a preset once even when several stops use it. Unreviewed risks keep the release on hold.

**Retire a visibility issue** only in a [promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md) with evidence that the original `retest` passes on the saved view and relevant neighboring cuts or phases. Require independent grayscale identification at teaching size, mapped verification and protected checks. Keep the learner explanation in `summary` and the private visual check in `retest`, keyed by exact preset ID. A pass can retire that issue while [Protocol View ratings](protocol-benchmark.md#rate-a-new-capture) or asset qualification remain held. Those holds still govern their own claims.

**Reassess severity separately.** A teaching change can reduce severity only when independent review of the revised experience demonstrates that the plausible wrong answer is avoided. Record the specific error and how reviewers distinguished it. A warning alone is insufficient. Count no resolution for a downgrade, wording change, hidden stop, renamed stop or narrower objective.

The [repair handoff](../../records/campaigns/ultrasound-guides-v1-1.md#current-handoff) links the original 18 tasks and the four dated comparisons. Freeze a [trial record](experiment-template.md) before tuning. [Screen protected views](protocol-benchmark.md#screen-before-expanding) before expanding the test. Review [form and orientation](protocol-benchmark.md#review-form-and-orientation) separately from identification. An interim readiness decision requires the same combined-study evidence as the final one.

## Make a change

1. Start with a fresh [restore](../../sites/workbench/README.md#prepare-a-guided-study) from the selected private package. Preserve the original archive and digest. Use Scanner’s explicit study override for a new acquisition. Keep exploratory views outside the [authored guide catalog](../../sites/workbench/guides/guides.js).
2. [Run a controlled comparison](protocol-benchmark.md#run-a-controlled-comparison). For changed anatomy, check the [acquisition model](refinement-spec.md#acquisition-modeling-standard) and [task qualification](refinement-spec.md#qualification-and-acceptance).
3. Run the [repository gates](../WORKFLOW.md#verification) and [paired player checks](../../sites/workbench/README.md#check-both-launchers). A changed selection requires a deliberate pin update. Test missing or changed bytes. Check representative saved planes and the ordered 49-frame fetal heart and 41-frame pelvis sequences. Inspect motion and anatomical fit separately from hash agreement.
4. Submit changes through the [promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md). Include the previous and proposed digests, scoped results, one reusable lesson, unresolved limits and only permitted evidence. Keep restricted reference images and private marks local. Build and restore a new private package before switching installations.

## Decision register

| Topic | Disposition | What would change it |
| --- | --- | --- |
| RV inflow | The issued replacement clears 85/85 ventricular and 16/16 tricuspid paths. The older obstructed control is separate. The private heart rebuild loses the sampled hinge at that issued pose. | Keep the issued path control. [Valve omission and masked readings](../../records/campaigns/ultrasound-heart-rebuild/results.md#what-the-valve-test-changed) distinguish a real echo from correct chamber and valve identification. Require both across phases before retirement. |
| Motion and measurements | Authored probe paths and discrete valve states. Continuous cardiac motion, flow and measurement qualification remain outside scope. | A new task needs independent evidence and acceptance criteria. |
| Reference media | 83 local clinical files cover 89 primary bindings. Three mismatches and four further stop-specific comparisons are withheld. The private installation adds 16 optional, stamped AI illustrations for breast, axilla and late pregnancy. | Recheck the exact files against the candidate list and attribution records before publication. |
| Previous playback | The [frozen tour specification](frozen-tours.md) describes old scans, Worked visits and coverage. Replay requires [archived Development](../../sites/workbench/README.md#historical-playback). The prior combined study differed at 13 fetal images and two outflow paths. | Reopen only for a named task. Neither archive is needed for regional startup or recovery. |
| Recovery | Keep the private v1.0 rollback alongside the v1.0.1 installation. The public Gallery archive omits private study inputs. | An independently verified second copy is needed for protection against loss of this machine. |

The [asset map](asset-map.md) and [decision ledger](../../records/campaigns/ultrasound-refinement/README.md) identify evidence retained for older acquisitions. Preserve the exact exports and assessments used by the [Library](../../reviews/ultrasound/README.md) independently of playback.
