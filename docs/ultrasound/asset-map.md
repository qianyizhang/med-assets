# Ultrasound Anatomy asset map

This record describes the packed study and its review method. Start new changes from the [regional v1.0 candidate](README.md). Apply historical thresholds only to matching tasks.

Use this map to find the expected owner for a rendered structure and the evidence for its current binding. The [refinement specification](refinement-spec.md) defines acquisition and rating requirements. The [Wave 5 plan](wave-5-plan.md) owns migration and exit criteria.

## Wave 5 survey baseline

| Surface | Survey scope | Primary anatomy and source coverage |
| --- | --- | --- |
| Standalone sweeps | 28 sweeps, 220 3D slots | 72 slots explicitly pinned to AssetKit. The remaining 148 contain 141 structural gaps and 7 proposed procedural exceptions. Three unpinned liver slots already match a registered export by digest. |
| Worked exams | 32 visits, 410 chapters | 178 chapters load an exact part through an existing sweep pin in the primary scene. These are pregnancy placenta or cord parts. Every chapter retains a primary anatomy gap. 59 chapters have a separate pinned companion. |
| Standalone cardiac | 17 selectable views | The procedural heart and separately fitted torso supply geometry without AssetKit bindings. Credit for a reviewed static leaflet companion stays with that use. |
| Bilateral carotid duplex | 18 stations | The station and source declarations identify Z-Anatomy acquisition anatomy, displayed skin and derived stitched lumina. Their inputs lack AssetKit bindings. |

The baseline survey at `1a4b4f2` replays the retained packed Gallery player (`481c97c99e99a4dc49a55214997017afac085702475eee169e04eef8cad170d4`) against the acquisition declarations from `56dcc04`. The [survey receipt](../../records/campaigns/ultrasound-refinement/wave-5-survey.json) records counts, the generated CSV identity and below-target reviews. The standalone cardiac and duplex apps are outside that packed release. Cardiac is enumerated from its current view and geometry code. Duplex coverage comes from the station protocol, extraction manifest and builder. It requires a rebuilt standalone witness before release admission.

The worked census uses the delivered scene models at each saved evidence frame. It records named mesh slots with occurrence counts, chapter-scoped companions and selected source-declared section labels and signal overlays. Shared source context can appear in multiple chapters. The totals count uses of parts. The two composed orientation tours reuse the standalone sweep bindings. Frame-by-frame visibility, all 2D layers, live browser playback and sonographic fidelity need separate evidence.

All 74 active pinned exports have a verified mesh review for at least one task. Among all 163 verified mesh review records, 13 score four 4s, 146 meet the new floor with at least one 3, and four fall below it. One below-target review concerns an active export, pancreas r02. The remaining three concern pancreas r01 and thyroid r03. Among the pinned primary uses, 27 standalone slots (5A) and 178 worked uses (5D) need a task-specific review. A task rating stays with its exact review, even when another chapter uses the same mesh. The recorded echo recipe review has separate evidence.

## AssetKit ownership and exceptions

Use AssetKit for every discrete structure, including contextual exteriors, ribs, vessels and lumina, ducts, cysts, nodes and fetal subparts. Look for compatible isolated parts first. Preserve the regional donor and frame wherever same-subject placement matters. Keep adjacent parts separable even when the renderer packages them together. Register each geometry-changing case adaptation with an exact revision, export and part, plus provenance through its revision `sourceIds`. Retain known fit, source and acquisition limits.

| Source region | Starting lineage |
| --- | --- |
| Abdomen and aorta | TotalSegmentator `s1233` and its registered subject-specific context |
| Thyroid and neck orientation | TotalSegmentator `s1127` with its own laterality, contact and source volumes |
| Bilateral duplex | Z-Anatomy cervical donor and current duplex frame. Reuse across worked carotid after case registration is evidenced. |
| Breast, axilla, pelvis and adult heart | Established HRA or governed regional atlas donors |
| Exteriors and skeleton | BodyParts3D where used, with independently registered regional fits |
| Pregnancy | The authored 7-, 12-, 20- and 32-week lineages and evidenced stage-specific donor parts |

Procedural exceptions cover diffuse layers or interfaces, acoustic effects, signal and measurement overlays, and kinematic deformation. A kinematic exception requires a separately governed static anatomy base. A layer or waveform exception carries its scope and reason in the chapter inventory. The modeled tracheal and vertebral surfaces and stage-specific gestational or amniotic cavity geometry require structural pins. Their acoustic effects and measurement overlays can have scoped exceptions. A missing binding is a structural gap. An exact pin with insufficient task evidence retains its binding and needs a task review. Exceptions approved for a named use can become candidates for a future procedural AssetKit record.

| Relation | Inventory meaning |
| --- | --- |
| `canonical` | The primary use resolves to an exact AssetKit export, possibly through an existing sweep pin. |
| `variant` | The primary use pins a case or pathology variant with recorded donor provenance. |
| `adapted-downstream` | An exact pin with a downstream operation limited to rigid placement, clipping, styling or composition. |
| `companion-only` | The exact export appears as a secondary anatomy view. The primary part has its own row. |
| `exception` | A recorded procedural use in one of the four allowed categories. Baseline classifications are candidates for Wave 5A confirmation. |
| `unmigrated-gap` | A current structural use lacks a conforming binding. A known donor or matching digest is recorded when available. |

## Inventory replay and checks

Generate the chapter–asset CSV directly from a [pinned Gallery release](../../sites/anatomy-gallery/README.md#recover-a-release-or-export-the-player). Use the checkout whose catalog matches that release. The historical launch receipt belongs to `1a4b4f2` and its retained baseline portable player. Its key is surface, visit/sweep/view/station, chapter where applicable, role and named part. Each row includes its description, representation, optional AssetKit reference and review, scores when bound, disposition, exception reason and remediation wave. The rating belongs to the exact teaching use. A pinned primary use with missing, incomplete, unverified or below-target evidence has a target wave for task review. A worked chapter counts as fully pinned when it has pinned primary geometry and no structural gaps in its primary scene or section inputs. The full deterministic CSV is generated under ignored `.artifacts` and its compact receipt is tracked under [retention](../WORKFLOW.md#retention).

```sh
uv run python experiments/ultrasound-sweep/survey_chapter_assets.py \
  "$RELEASE" --manifest-sha256 "$MANIFEST_SHA256" \
  .artifacts/ultrasound-asset-governance/current-inventory.csv --write
```

Hydrate the reviewed AssetKit mesh exports for the matching checkout. Use `--check` to compare a previously generated CSV. To replay the historical launch receipt, use the original checkout and pass the retained `ultrasound-player` directory using the portable command recorded at that revision. The replay checks the shipped standalone catalog, digests for all standalone meshes and worked chapter anchors. The [Wave 5A checkpoint](../../records/campaigns/ultrasound-refinement/wave-5a/README.md) records the candidate separately and links the scoped exception decisions.

Run the Wave 5A declaration gate in the matching historical checkout, including a Git LFS pointer-only checkout. The Wave 5A hydrated gate checks its packed release against the independently recorded manifest identity. It replays the inventory and applies the recorded standalone disposition decisions.

```sh
survey=experiments/ultrasound-sweep/survey_chapter_assets.py
approvals=records/campaigns/ultrasound-refinement/wave-5a/exceptions.json
uv run python "$survey" gate-metadata --exceptions "$approvals"
uv run python "$survey" gate-release "$RELEASE" "$RELEASE/manifest.json" --packed \
  --manifest-sha256 "$MANIFEST_SHA256" \
  --baseline .artifacts/ultrasound-asset-governance/chapter-asset-inventory.csv \
  --exceptions "$approvals" \
  --inventory-csv .artifacts/ultrasound-asset-governance/wave-5a-current.csv
```

Add `--require-closed` to check whether the wave can close. The hydrated gate requires current task reviews for all pinned standalone uses. Use the same `--packed` input with `preview-lock`. The legacy portable-export inputs remain available for replay. Standalone cardiac and carotid duplex need their own runtime witnesses when those waves change them.

The `gate-release` example above checks the historical Wave 5A Worked catalog. For the active catalog, run `gate-metadata --canonical-worked`. For the [combined Wave 5 closeout](../../records/campaigns/ultrasound-refinement/wave-5-closeout.md), pass the sealed combined release, the retained Wave 5B Worked package and the accepted cumulative Wave 5C–5E overlay to the hydrated gate. Use a fresh evidence directory.

```sh
uv run python "$survey" gate-metadata --canonical-worked --require-closed
uv run python "$survey" gate-worked-release "$RELEASE" \
  --manifest-sha256 "$MANIFEST_SHA256" \
  --baseline .artifacts/ultrasound-asset-governance/chapter-asset-inventory.csv \
  --baseline-worked .artifacts/wave-5b-closeout/worked-final \
  --approved-overlay .artifacts/wave-5e-bundles/wave-gate/cumulative \
  --output "$FRESH_INVENTORY"
```

The combined gate verifies packed routes, approved page changes and both standalone namespaces against the exact decision. The historical row ledgers retain each unresolved use and hold. For an explicit Wave 5B rollback replay, select the retained Wave 5B package with `--worked-package` and use its original Wave 5A predecessor and overlay pins. [Wave 5B closeout](../../records/campaigns/ultrasound-refinement/wave-5b/README.md)

## Asset classes and where they live

| Asset class | What it is | Canonical location | Governed by |
| --- | --- | --- | --- |
| **1. CT-derived normal exteriors** | Refined TotalSegmentator `s1233` (abdomen/aorta) and `s1127` (neck) `.mesh` exports in voxel-index RAS frame (one source reconstruction can supply multiple display crops). | `models/{liver,kidney_right,kidney_left,spleen,gallbladder,pancreas,ivc,portal_vein}_s1233/`, `models/aorta/`, `models/{thyroid,trachea,carotid_right,carotid_left}_s1127/` | **AssetKit** (`asset.record.json` + LFS `.mesh` + exact workbench `meshSha256` reviews). |
| **2. Atlas-adapted models** | Reusable ultrasound exteriors adapted from canonical upstream repository donors (`models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`) with explicit upstream `sourceIds`. | `models/breast_ultrasound/`, `models/axilla_ultrasound/` (`r02`), `models/pregnancy_late_ultrasound/` (`r04` placenta), `models/pregnancy_mid_ultrasound/` (`r02` heart) | **AssetKit** (linked to upstream donor lineage; verified in Asset Library). |
| **3. Project-authored modeled stages** | Deterministic multi-port meshes for gestational stages where no stage-calibrated patient CT/atlas exists (`7`, `12`, `20`, `32` weeks). | `models/pregnancy_{early,first,mid,late}_ultrasound/` + field recipes in `experiments/ultrasound-sweep/{build_early_pregnancy,pregnancy_anatomy,gestational_anatomy}.py` | **AssetKit** (`authored-sweep` frame + replayable recipes + scoped companion reviews). |
| **4. Clinical pathology & internal anatomy** | Replayable Blender/Python teaching geometry based on governed normal CT and HRA exports. The worked tours disclose the authored anatomy and the limits of the comparison. | Dedicated multi-part packages under `models/` + scoped `cases/*/consumer.json` companion bindings | **AssetKit** (`sourceIds` pinning the governed normal base + independent 4-axis review). |
| **5. Worked-case analytic exercises & acquisition states** | Live JS analytic raycasters (`tissue(...)` ellipsoids/tubes), Doppler gates, M-mode, calipers, limited-window retries, and clinical reports across 32 visits (410 chapters). | `experiments/ultrasound-sweep/cases/{organs,vascular,pregnancy,echo}/` (`cases.json`, `playable-*.js`, `consumer.json`) | Wave 5 migrates legacy structural primitives to AssetKit. Lesson recipes own acquisition, scoped signals, calipers and reports. The case, geometry and tour checks verify playback. |
| **6. Acquired comparisons and Gallery playback packs** | Licensed media, 28 frozen sweep archives, and a worked-exam layer with two digest-bound archives. | [Standalone packs](../../experiments/ultrasound-sweep/gallery-discovery/README.md) and [worked-exam packs](../../experiments/ultrasound-sweep/gallery-worked/README.md). | **Gallery delivery and retention** through `ultrasound_discovery.py`, `ultrasound_worked.py` and the Gallery Worker manifest. |

## Historical Wave 4 coverage across the 10 exam families

| Exam family | Standalone sweeps with native targets | AssetKit coverage through Wave 3B | Acquisition exercises | Wave 4 companion coverage and remaining gaps |
| --- | --- | --- | --- | --- |
| **Abdomen** (`4` cases, `49` ch) | `liver`, `gallbladder`, `pancreas`, `spleen`, `kidney-right`, `kidney-left`, `portal-vein`, `aorta`, `ivc` | All 9 `s1233` organs/vessels native; 9 `abdomen-survey` chapters bound | Doppler/spectral waveforms, caliper exercises, limited-window bowel-gas shadow retry | **Wave 4A and follow-up:** 12 pathology companions covering gallbladder wall, lumen and calculus positions, right renal dilation, bladder filling and emptying, and the hepatic vein–caval junction. |
| **AAA screening** (`3` cases, `20` ch) | `aortic-screening` | `s1233` aorta screening crop native; `aaa-negative / mid-aorta` bound | Indeterminate bowel-gas views, outer-wall AP caliper mechanics | **Wave 4A:** 2 additional `aaa-positive` chapters with the authored fusiform sac, lumen and mural thrombus. |
| **Carotid** (`3` cases, `70` ch) | `carotid-right`, `carotid-left` | Bilateral `s1127` CCA + thyroid/trachea context native; 2 `carotid-normal` chapters bound | Color/spectral Doppler angle, velocity ratios, distal retry states | **Wave 4A:** 3 additional chapters covering the right bifurcation and proximal ICA plaque. The normal chapter uses the bifurcation exterior alone. |
| **Thyroid** (`3` cases, `21` ch) | `thyroid-right`, `thyroid-left` | `s1127` smooth thyroid `r04` + trachea + carotids native; 3 `thyroid-normal` chapters bound | Lower-pole limited retries, cervical node level mapping | Four nodule-visit chapters show the superior gland, longitudinal lobe and two dedicated lesion views. Each dedicated view opens on the smooth case nodule and offers the irregular, foci-bearing comparison. |
| **Breast & Axilla** (`4` cases, `16` ch) | `breast`, `breast-subareolar`, `axilla` | HRA-derived breast mantle + papilla (`r01`/`r02`), HRA-adapted axillary capsule + hilum (`r02`), 3 chapters bound, all 14 worked reviews refreshed | Simple cyst acoustic enhancement, retroareolar limited retries (ducts remain held) | The duct hold and worked cyst acquisition scope continue. |
| **Pregnancy (4 stages)** (`12` cases, `197` ch) | 11 sweeps (`early`, `first`, `mid`, `late`) | All 4 stages native including HRA-adapted late placenta (`r04`) & adapted mid cardiac shell (`r02`); 13 chapters bound | Biometry calipers, M-mode heart rate, UA Doppler, fluid quantification | **Wave 4B:** Two chapters show the authored tubal sac and separate right ovary. One shows the distinct posterior fetal neck fluid and amnion. |
| **Adult Echo** (`3` cases, `37` ch) | Separate interactive cardiac package (`cardiac/`) | `echo-aortic-stenosis` cusp 1 review bound via AssetKit recipe review | Color/CW/PW Doppler gradients, cine loops, limited views | **Wave 4B:** Five structural chapters show individually selectable mitral or tricuspid leaflets in a static atlas pose. |

Seven added pathology companions bring six more chapters into governed coverage. The survey’s `ivc-long` already had a governed CT sweep. Its authored hepatic confluence now sits alongside that sweep. The added sagittal bladder view supplies the sixth distinct chapter. The Library includes 41 standalone exports from 19 owners and 33 Wave 4 exports from nine more owners.

## Held and deferred 3D tasks

- **Breast ducts, pancreas and right kidney.** Independent review qualified two exact standalone duct exports at the scoped 12,000-triangle cap. The breast survey task locates the modeled duct beside the gland. The focused sweep task locates the branch beneath the right papilla. The Worked duct tasks remain held. The pancreas exterior is available for orientation. Its raw scan section failed review. The right-kidney pole-to-pole chord crosses the medial recess, so the continuous-tissue caliper task stays open. [Wave 5A breast and axilla checkpoint](../../records/campaigns/ultrasound-refinement/wave-5a/README.md#breast-and-axilla-checkpoint)
- **Carotids, cervical nodes and organ subdivisions.** The [opt-in thyroid pilot](../../records/campaigns/ultrasound-refinement/wave-5b-trial/README.md#independent-asset-ratings) verified bilateral level III node placement with separate cortex and hilum. Additional cervical node levels, left carotid, external carotid (ECA) and vertebral artery (VA) chapter-specific detail, and normal organ subparts still need suitable sources and reviewed placements.
- **Worked acquisitions.** The bowel-gas shadow and repeat window are acquisition effects. Wave 5B registered the governed left cyst in both saved planes. [Canonical decisions](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) The omphalocele membrane, herniated bowel and altered cord require governed variants in Wave 5D.

The [independent follow-up](../../records/campaigns/ultrasound-refinement/wave-4-review/README.md), [Wave 4A receipt](../../records/campaigns/ultrasound-refinement/wave-4a/README.md) and [Wave 4B receipt](../../records/campaigns/ultrasound-refinement/wave-4b/README.md) list the exact packages and chapter bindings. The worked cases supply acquisition, Doppler and measurement evidence.

## Key readers & verification entry points

- **AssetKit registry & impact:** `uv run assetkit validate`, `uv run assetkit find <term>`, `uv run assetkit impact <export-ref>`
- **Workbench & review packages:** `experiments/ultrasound-sweep/development/asset-reviews/*/reviews.json` (plus the [Workbench frontend](../../sites/workbench/ultrasound/frontend/) for chapter requirements and open gaps)
- **Gallery discovery & admission:** `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/tools/ultrasound_discovery.py`, `sites/anatomy-gallery/tools/ultrasound_progress.py`
- **Repository gates:** `uv run python tools/verify.py offline` and `uv run python tools/verify.py payload-integrity`
