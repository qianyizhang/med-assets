# Ultrasound Anatomy asset map

This is the canonical inventory of **what kinds of assets exist** in the Ultrasound Anatomy study, **where they live**, and **what is governed by AssetKit vs. recipe-governed vs. queued for Wave 4**. See [Ultrasound refinement specification](ULTRASOUND_REFINEMENT_SPEC.md) for campaign gates and [AG-GAL-032](../records/work-items/items/AG-GAL-032-ultrasound-asset-discovery.md) for Gallery Discovery.

## Coverage snapshot (as of Wave 3B close)

| Dimension | Current state | Scope & ceiling |
| --- | --- | --- |
| Standalone sweeps | **28 / 28 native** (`14` CT + `14` modeled/atlas-adapted) | Complete. Legacy unpinned sweep projection in `src/assetkit/delivery.py` is retired. |
| Gallery Discovery (`AG-GAL-032`) | **28 sweeps · 73 keyframes · 41 Library exports (19 owners)** | Standalone sweeps live offline in Gallery Use Cases + Asset Library; 32 worked visits queued for Wave 4B. |
| Worked chapters (410 across 32 visits) | **31 / 410** natively bound via scoped companions | **Ceiling is structural/pathological coverage across all 10 exam families — NOT `410 / 410`.** Pure acquisition, Doppler, caliper, and limited-window chapters remain recipe-governed. |
| Acquired clinical comparisons | **60 distributable plates + 23 noncommercial citations** | Distributable plates ship with credits/licenses; noncommercial references stay citation-only. |
| Remaining structural/pathology gaps | **8 declared workbench gaps** | Wave 4A covers the 6 core Abdomen + Vascular/Neck packets; Wave 4B covers Echo leaflets + Pregnancy abnormal + worked-exam Gallery promotion. |

## Asset classes and where they live

| Asset class | What it is | Canonical location | Governed by |
| --- | --- | --- | --- |
| **1. CT-derived normal exteriors** | Refined TotalSegmentator `s1233` (abdomen/aorta) and `s1127` (neck) `.mesh` exports in voxel-index RAS frame (one source reconstruction can supply multiple display crops). | `models/{liver,kidney_right,kidney_left,spleen,gallbladder,pancreas,ivc,portal_vein}_s1233/`, `models/aorta/`, `models/{thyroid,trachea,carotid_right,carotid_left}_s1127/` | **AssetKit** (`asset.record.json` + LFS `.mesh` + exact workbench `meshSha256` reviews). |
| **2. Atlas-adapted models** | Reusable ultrasound exteriors adapted from canonical upstream repository donors (`models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`) with explicit upstream `sourceIds`. | `models/breast_ultrasound/`, `models/axilla_ultrasound/` (`r02`), `models/pregnancy_late_ultrasound/` (`r04` placenta), `models/pregnancy_mid_ultrasound/` (`r02` heart) | **AssetKit** (linked to upstream donor lineage; verified in Asset Library). |
| **3. Project-authored modeled stages** | Deterministic multi-port meshes for gestational stages where no stage-calibrated patient CT/atlas exists (`7`, `12`, `20`, `32` weeks). | `models/pregnancy_{early,first,mid,late}_ultrasound/` + field recipes in `experiments/ultrasound-sweep/{build_early_pregnancy,pregnancy_anatomy,gestational_anatomy}.py` | **AssetKit** (`authored-sweep` frame + replayable recipes + scoped companion reviews). |
| **4. Clinical pathology & internal anatomy** *(Wave 4)* | Replayable Blender-sculpted pathology and internal structures authored **on top of** governed normal CT/HRA bases (explicitly labeled *authored teaching pathology*). | Dedicated multi-part packages under `models/` (Wave 4A/4B) + scoped `cases/*/consumer.json` companion bindings | **AssetKit** (`sourceIds` pinning the governed normal base + independent 4-axis review). |
| **5. Worked-case analytic exercises & acquisition states** | Live JS analytic raycasters (`tissue(...)` ellipsoids/tubes), Doppler gates, M-mode, calipers, limited-window retries, and clinical reports across 32 visits (410 chapters). | `experiments/ultrasound-sweep/cases/{organs,vascular,pregnancy,echo}/` (`cases.json`, `playable-*.js`, `consumer.json`) | **Recipe-governed** (verified by `verify_cases.py`, `verify-case-geometry.mjs`, `verify-case-tours.mjs`, and family review hashes in `development/asset-reviews/`). |
| **6. Acquired clinical references & Gallery playback packs** | Licensed clinical ultrasound stills/cines, plus 28 frozen LFS sweep archives (`~129 MiB`) and digest-bound catalog enabling zero-localhost offline Gallery playback. | `experiments/ultrasound-sweep/research/`, `experiments/ultrasound-sweep/cases/acquired/`, `experiments/ultrasound-sweep/gallery-discovery/` (`catalog.json`, `receipt.json`, `*.zip`) | **Gallery Admission + Retention** (`sites/anatomy-gallery/library-admission.json`, `tools/ultrasound_discovery.py`, `tools/verify.py`). |

## Coverage map across the 10 exam families

| Exam family | Standalone sweeps (all native) | Current AssetKit coverage | Recipe-governed (no static mesh needed) | Remaining Wave 4 structural/pathology gaps |
| --- | --- | --- | --- | --- |
| **Abdomen** (`4` cases, `49` ch) | `liver`, `gallbladder`, `pancreas`, `spleen`, `kidney-right`, `kidney-left`, `portal-vein`, `aorta`, `ivc` | All 9 `s1233` organs/vessels native; 9 `abdomen-survey` chapters bound | Doppler/spectral waveforms, caliper exercises, limited-window bowel-gas shadow retry | **Wave 4A:** (1) Gallbladder wall/lumen + supine/decubitus mobile calculus (`abdomen-biliary-stone`); (2) Dilated right renal pelvis/calyces + pre/postvoid bladder (`abdomen-renal-obstruction`); (3) Hepatic veins & IVC junction (`abdomen-survey`) |
| **AAA screening** (`3` cases, `20` ch) | `aortic-screening` | `s1233` aorta screening crop native; `aaa-negative / mid-aorta` bound | Indeterminate bowel-gas views, outer-wall AP caliper mechanics | **Wave 4A:** AAA fusiform sac + aortic wall/lumen + mural thrombus (`aaa-positive`) |
| **Carotid** (`3` cases, `70` ch) | `carotid-right`, `carotid-left` | Bilateral `s1127` CCA + thyroid/trachea context native; 2 `carotid-normal` chapters bound | Color/spectral Doppler angle, velocity ratios, distal retry states | **Wave 4A:** Carotid bifurcation (CCA → ICA/ECA) + eccentric plaque (`carotid-plaque` / `carotid-normal`) |
| **Thyroid** (`3` cases, `21` ch) | `thyroid-right`, `thyroid-left` | `s1127` smooth thyroid `r04` + trachea + carotids native; 3 `thyroid-normal` chapters bound | Lower-pole limited retries, cervical node level mapping | **Wave 4A:** Suspicious TR5 thyroid nodule with irregular margin & echogenic foci (`thyroid-nodule`) |
| **Breast & Axilla** (`4` cases, `16` ch) | `breast`, `breast-subareolar`, `axilla` | HRA-derived breast mantle + papilla (`r01`/`r02`), HRA-adapted axillary capsule + hilum (`r02`), 3 chapters bound, all 14 worked reviews refreshed | Simple cyst acoustic enhancement, retroareolar limited retries (ducts remain held) | No Wave 4A blocker (worked cyst/ducts remain cleanly scoped) |
| **Pregnancy (4 stages)** (`12` cases, `197` ch) | 11 sweeps (`early`, `first`, `mid`, `late`) | All 4 stages native including HRA-adapted late placenta (`r04`) & adapted mid cardiac shell (`r02`); 13 chapters bound | Biometry calipers, M-mode heart rate, UA Doppler, fluid quantification | **Wave 4B:** Right tubal ectopic complex (adapting `anatomy:hra:ovaries`) + increased nuchal translucency (`pregnancy-early/first-abnormal`) |
| **Adult Echo** (`3` cases, `37` ch) | Separate interactive cardiac package (`cardiac/`) | `echo-aortic-stenosis` cusp 1 review bound via AssetKit recipe review | Color/CW/PW Doppler gradients, cine loops, limited views | **Wave 4B:** Individually selectable mitral & tricuspid valve leaflets (`echo-normal` / `echo-aortic-stenosis`) |

## Key readers & verification entry points

- **AssetKit registry & impact:** `uv run assetkit validate`, `uv run assetkit --native-only find <term>`, `uv run assetkit --native-only impact <export-ref>`
- **Workbench & review packages:** `experiments/ultrasound-sweep/development/asset-reviews/*/reviews.json` (plus `assets-abdomen.js` and `assets-exams.js` declaring chapter requirements and open gaps)
- **Gallery discovery & admission:** `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/tools/ultrasound_discovery.py`, `sites/anatomy-gallery/tools/ultrasound_progress.py`
- **Repository gates:** `uv run python tools/verify.py offline` and `uv run python tools/verify.py payload-integrity`
