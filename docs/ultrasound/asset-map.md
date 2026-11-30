# Ultrasound Anatomy asset map

This is the canonical inventory of Ultrasound Anatomy asset types, their owners, and remaining campaign work. See [Ultrasound refinement specification](refinement-spec.md) for campaign gates and [AG-GAL-032](../../records/work-items/items/AG-GAL-032-ultrasound-asset-discovery.md) for Gallery Discovery.

## Coverage after the Wave 4 independent review

| Dimension | Current state | Scope & ceiling |
| --- | --- | --- |
| Standalone sweeps | **28 / 28 native** (`14` CT + `14` modeled/atlas-adapted) | Complete. Legacy unpinned sweep projection in `src/assetkit/delivery.py` is retired. |
| Gallery playback | **28 sweeps · 73 keyframes · 74 ultrasound Library exports (28 owners) · 32 worked visits** | Standalone sweeps and worked exams run offline from the local Gallery build. |
| Worked chapters (410 across 32 visits) | **59 / 410** natively bound through scoped companions and exemplars | Structural and pathological orientation covers all ten exam families. Acquisition, Doppler, caliper, and limited-window tasks remain recipe-governed. |
| Acquired clinical comparisons | Licensed media and source-only citations | The standalone and worked players carry their permitted media and credit. Noncommercial comparisons remain citation-only. |
| Remaining scope | Clinical qualification and acquisition-specific gaps | Individual chapters retain gaps for tasks outside the named 3D reviews. |

## Asset classes and where they live

| Asset class | What it is | Canonical location | Governed by |
| --- | --- | --- | --- |
| **1. CT-derived normal exteriors** | Refined TotalSegmentator `s1233` (abdomen/aorta) and `s1127` (neck) `.mesh` exports in voxel-index RAS frame (one source reconstruction can supply multiple display crops). | `models/{liver,kidney_right,kidney_left,spleen,gallbladder,pancreas,ivc,portal_vein}_s1233/`, `models/aorta/`, `models/{thyroid,trachea,carotid_right,carotid_left}_s1127/` | **AssetKit** (`asset.record.json` + LFS `.mesh` + exact workbench `meshSha256` reviews). |
| **2. Atlas-adapted models** | Reusable ultrasound exteriors adapted from canonical upstream repository donors (`models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`) with explicit upstream `sourceIds`. | `models/breast_ultrasound/`, `models/axilla_ultrasound/` (`r02`), `models/pregnancy_late_ultrasound/` (`r04` placenta), `models/pregnancy_mid_ultrasound/` (`r02` heart) | **AssetKit** (linked to upstream donor lineage; verified in Asset Library). |
| **3. Project-authored modeled stages** | Deterministic multi-port meshes for gestational stages where no stage-calibrated patient CT/atlas exists (`7`, `12`, `20`, `32` weeks). | `models/pregnancy_{early,first,mid,late}_ultrasound/` + field recipes in `experiments/ultrasound-sweep/{build_early_pregnancy,pregnancy_anatomy,gestational_anatomy}.py` | **AssetKit** (`authored-sweep` frame + replayable recipes + scoped companion reviews). |
| **4. Clinical pathology & internal anatomy** | Replayable Blender/Python teaching geometry based on governed normal CT and HRA exports. The worked tours disclose the authored anatomy and the limits of the comparison. | Dedicated multi-part packages under `models/` + scoped `cases/*/consumer.json` companion bindings | **AssetKit** (`sourceIds` pinning the governed normal base + independent 4-axis review). |
| **5. Worked-case analytic exercises & acquisition states** | Live JS analytic raycasters (`tissue(...)` ellipsoids/tubes), Doppler gates, M-mode, calipers, limited-window retries, and clinical reports across 32 visits (410 chapters). | `experiments/ultrasound-sweep/cases/{organs,vascular,pregnancy,echo}/` (`cases.json`, `playable-*.js`, `consumer.json`) | **Recipe-governed** (verified by `verify_cases.py`, `verify-case-geometry.mjs`, `verify-case-tours.mjs`, and family review hashes in `development/asset-reviews/`). |
| **6. Acquired comparisons and Gallery playback packs** | Licensed media, 28 frozen sweep archives, and a worked-exam layer with two digest-bound archives. | [Standalone packs](../../experiments/ultrasound-sweep/gallery-discovery/README.md) and [worked-exam packs](../../experiments/ultrasound-sweep/gallery-worked/README.md). | **Gallery delivery and retention** through `ultrasound_discovery.py`, `ultrasound_worked.py` and the Gallery Worker manifest. |

## Coverage map across the 10 exam families

| Exam family | Standalone sweeps (all native) | AssetKit coverage through Wave 3B | Recipe-governed (no static mesh needed) | Wave 4 companion coverage and remaining gaps |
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

- **Breast ducts, pancreas and right kidney.** Duct ports remain above their delivery budget. The pancreas exterior is available for orientation; the raw scan section failed review. The kidney pole-to-pole chord crosses the medial recess, so the continuous-tissue caliper task stays open.
- **Carotids, cervical nodes and organ subdivisions.** Left carotid, external carotid (ECA) and vertebral artery (VA) chapter-specific detail, registered cervical node levels and normal organ subparts still need suitable sources and reviewed placements.
- **Acquisition-only teaching.** The bowel-gas shadow and repeat window, simple cyst and omphalocele remain in the worked acquisitions. Their acoustic appearance or finding has no qualified standalone 3D counterpart here.

The [independent follow-up](../../records/campaigns/ultrasound-refinement/wave-4-review/README.md), [Wave 4A receipt](../../records/campaigns/ultrasound-refinement/wave-4a/README.md) and [Wave 4B receipt](../../records/campaigns/ultrasound-refinement/wave-4b/README.md) list the exact packages and chapter bindings. The worked cases supply acquisition, Doppler and measurement evidence.

## Key readers & verification entry points

- **AssetKit registry & impact:** `uv run assetkit validate`, `uv run assetkit --native-only find <term>`, `uv run assetkit --native-only impact <export-ref>`
- **Workbench & review packages:** `experiments/ultrasound-sweep/development/asset-reviews/*/reviews.json` (plus `assets-abdomen.js` and `assets-exams.js` declaring chapter requirements and open gaps)
- **Gallery discovery & admission:** `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/tools/ultrasound_discovery.py`, `sites/anatomy-gallery/tools/ultrasound_progress.py`
- **Repository gates:** `uv run python tools/verify.py offline` and `uv run python tools/verify.py payload-integrity`
