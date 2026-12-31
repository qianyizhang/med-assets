# Ultrasound Anatomy v1.0.1

**Six visibility issues retire and 12 remain open.** All 44 guides, 123 stops and 116 presets retain their routes and learning objectives. This incremental [promotion](../adr/0008-promote-ultrasound-guides-by-pr.md) shipped on [GitHub Pages](https://qianyizhang.github.io/med-assets/) with [PR #337](https://github.com/qianyizhang/med-assets/pull/337) and separately in [Gallery 0.4.1](https://med-assets-model-survey.landy123007.chatgpt.site/guides/?from=gallery). Local installations require a separate update. The [v1.1 target](README.md#known-issues-and-the-v11-target) remains on hold.

## Teaching decisions

The owner selected existing comparisons from [the repair review](https://github.com/qianyizhang/med-assets/pull/335/artifacts/1). We used the smaller fitted assembly, including the native carotid fork. The [original questions](../../records/campaigns/ultrasound-guides-v1.0.1-retests.json) remain in the regression screen. The [live register](../../sites/workbench/guides/known-issues.json) owns the other 12. No new issues were added.

| Task and stop | Evidence for retirement | Limit to preserve |
| --- | --- | --- |
| #04 elbow · `#first/3/3` | The free cord clears the arm. Both masked readers followed the bend into both segments on cuts 12–14. All 14 joint marks matched in the original comparison. | A wrist can leave the plane. The larger reconstruction has different pixels on all 25 cuts. |
| #09 axial spine · `#pregnancy/8/1` | The 80 mm field keeps the torso and all three echoes together. Of 30 center marks, 28 hit and two missed by at most 0.16 mm. | Keep the original narrow and wide views as controls. |
| #13 renal branch · `#abdomen/9/0` | Ten junction and ten tip marks matched. The lower branch stays connected on adjacent sections. The transverse control and obstruction geometry are unchanged. | Other pockets can still appear detached. |
| #14 short iliac · `#abdomen/10/1` | In the case without aneurysm the vein stays visible. The two readers tracked the artery both ways on cuts 13–21, including direct entry challenges. All 54 decisions matched. | The earlier wrong-vessel reading remains a control. This example does not teach the fork. |
| #15 long iliac · `#abdomen/10/2` | All 20 endpoint marks matched. Turning 90° in Explore and resetting reproduced the paired images in both languages. | This is the aneurysm case. Turn within this case to compare axes. |
| #18 lateral neck node · `#thyroid/2/0` | Both readers distinguished the node from the vessel on cuts 12–14. Six center marks matched, four definite. Six negative controls were rejected. | The lower margin fades. This decision concerns identity only. |

The 95° right-foot approach keeps the heel and uses the corrected full field with the original 82 mm focus. It earns no issue credit. The owner accepted **Limited** for #06 after two readers found no reproducible full gap. Corners fade and cut 17 retains a notch. Keep the lip in the queue. #01 remains partial. #08 requires a changed patch assignment, outside the current contract. The illustrative #17 branch, alternative hand, cardiac reconstruction and new renderer are excluded.

## What the comparison establishes

Fresh captures from the restored candidate reproduced all 363 saved and adjacent scan/map pairs in the earlier reduced-study review. Both masked AI readers had inspected the exact saved scan for each retirement and at least one adjacent scan. #14 has exact matches for cuts 13 and 14, with cut 12 also checked in the new deck. Relative to v1.0, 68 of 363 scan images and 37 maps changed. The deck covers 123 stops. The ordered portable sweep check matched Workbench on 2,991 learner positions. This evidence describes simulator behavior. There was no new clinical or learner study.

- **Affected regions.** The existing comparison gate ran against the [v1.0 baseline](../../records/campaigns/ultrasound-relationship-baseline.json). All 12 claimed checks cleared across 111 series and 2,807 positions. G1 covers the free cord and insertion, G2 the native neck vessels, G3 the aneurysm, G6 both mid-pregnancy insertion states and G7 plaque containment. Eight existing coarse plaque labels remain outside the host. The fitted jugular no longer matches the capped source byte-for-byte. The [binding index](../../reviews/ultrasound/guide-bindings.json) records that distinction. The jugular and trunk draft decisions were rechecked. Ten pair bindings changed only in Guides usage. Their geometry decisions, hashes and rationales are unchanged.
- **Whole study.** The 145-series, 3,657-position comparison still blocks on the known wrong chamber identification in #16 and grants zero whole-study repair claims. All 34 series outside the five affected regions matched the control. The [unmodified gate](../../src/med_assets/ultrasound/validation/repair.py) retains its adverse finding. The owner explicitly limited this patch to the unrelated changes. The right-inflow prompt now warns about reversal. It earns no credit. Keep [#16 and G4](../../records/campaigns/ultrasound-heart-rebuild/results.md#reopening-conditions) separate. G5 still needs independent registration.
- **Next control.** The [v1.0.1 relationship ledger](../../records/campaigns/ultrasound-relationship-v1.0.1.json) preserves all 67 checks and both remaining groups. It is the control for subsequent comparisons. The report-only screen covered 116 presets and referred 34 for local review. Referrals do not count as teaching issues.

A reusable lesson from this release is to compare ordered image and map hashes before carrying forward a reading. Identical stop names can point at different anatomy.

## Published copies

The [Pages deployment](https://github.com/qianyizhang/med-assets/actions/runs/52688591376) and Gallery build 20 use the same 58 Guides files from `ed09ba49`. That Pages build also included Echo Atlas. Gallery adds the standalone inventory. The hosting layer inserts a script into the HTML response. The other 58 Gallery responses match their stored hashes.

The [build 20 receipt](https://github.com/qianyizhang/med-assets/blob/34bb68dce5d63eaa49a29d28b12cd469ad1ce1b0/sites/anatomy-gallery/snapshot-reference.json#L45-L88) pins the deployed Worker and recovery inputs. The release keeps build 18’s Library, teaching evidence, presentation, snapshot and stored Gallery HTML. Only the Guides files and changelog changed. The 13 new objects (16,568,793 bytes) passed readback. The temporary upload route returned 404 with the staging credential after deployment.

Chrome matched the opening scans, tissue maps and cues at nine sampled stops and all 12 issue summaries in both languages on both sites. Entry and return worked from Gallery Use Cases. The Gallery preview also passed the missing-pack retry. These checks cover delivery and preserve the [known limitations](README.md#known-issues-and-the-v11-target).

Fresh downloads of both recovery archives reproduced the complete release byte for byte. Use those pins for exact replay. A fresh Gallery build from `ed09ba49` also picks up seven unrelated review documents. The published patch kept the earlier versions of those documents and compiled the existing `src/content/gallery-worker.mjs` from the Site source against the updated route tables.

The [current Gallery receipt](../../sites/anatomy-gallery/snapshot-reference.json) records the latest deployment. To recover build 20 offline, [combine the verified build 18 archive with the patch](../../transport/README.md#gallery-release-recovery).

## Replay and rollback

| Input | SHA-256 |
| --- | --- |
| v1.0 study | `e3269372dba428793c547c4c1f7358c51d0d65b0e516e0fc1eeaf204c374ed09` |
| v1.0.1 study | `01bb141c9ba8eff8f798da91a2504aac5e27de7068f4d5a8eacdd5a30b764bbd` |
| Learner projection | `4ad3d52a21e2ac46f604c2e000119c46ffeff27b3593fe8a531a99de282ef52c` |
| Public input inventory | `d9e7345686cbc74df1367628ab4bdd5c703a27cf0aa969b43e1673b37d585b56` |
| Source rebuild and matching Pages inventory at [#393](https://github.com/qianyizhang/med-assets/pull/393) | `f3f91ac39e3e908fe03b591400fb3a0869b19a8cdbf4445e1ed5abc68690ded4` |
| Local Pages rehearsal with Echo Atlas | `bf1b0e7ab06bb2ee968b0e66563fb09e359b36a713c44ede92263323b2058fae` |

The [public data revision](https://github.com/qianyizhang/med-assets/tree/9edc65371d38f0b3d3a5fea5a2ec4fd2c39d9982) retains the 24 selected packs, 29 unchanged comparison files, release index and inventory. It excludes the private registration, original clinical collection, experimental controls and old player shell. The [Pages recipe](../../sites/workbench/delivery/README.md#github-pages-from-main) rebuilds the player over approved public data. To regenerate the scans and packs, use the [private source rebuild](../../sites/workbench/README.md#rebuild-guides-from-source) with the retained calibration inputs. Use [Workbench recovery](../../sites/workbench/README.md#prepare-a-guided-study) for authorized private replay. Retain the reduced fit, original and revised cues, control and reader evidence with the [calibration record](../../records/campaigns/ultrasound-guides-calibration/results.md#local-review-and-recovery). Restore into a separate directory and check both players before switching.

To roll back, revert the selection PR as a unit, including the public revision, catalog, binding index, issue register and ledger selector. The [pre-patch checkout](https://github.com/qianyizhang/med-assets/tree/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95) and `pages-public-v1-3aec8ea5` retain the previous source and public inputs. Verify the complete build and both languages again.
