---
description: Upgrade runtime B-mode ultrasound rendering through a reusable core simulation framework, protocol-standard reference keyframes, a 0–4 clinical rubric, an interactive Workbench vibe-test board, and iterative resolution of the 22 Wave 5 playback holds.
scope: multi-session B-mode realism, core simulation framework, and Wave 5 hold resolution
status: historical
last_update: 2026-12-04
document_class: coordination
---

# Ultrasound B-mode optimization & Wave 5 holds campaign

This December 4 plan records the original proposals and decisions. For current qualification, scanner controls and private inputs, use the [Workbench guide](../../sites/workbench/README.md). The [combined closeout](ultrasound-refinement/wave-5-closeout.md) records the original playback holds. The proposed board paths and execution sequence below are historical.

**Policies** · [ADR 0002 · Runtime modules](../../docs/adr/0002-promote-runtime-code-into-deep-modules.md) · [ADR 0003 · Universal atlas reuse](../../docs/adr/0003-universal-atlas-base-and-reuse.md) · [Asset quality rubric](../../docs/guides/asset-quality.md) · [Ultrasound refinement spec](../../docs/ultrasound/refinement-spec.md)

---

## 1. Destination

Every maintained ultrasound exam in `med-assets` renders clinically recognizable B-mode keyframes grounded in **protocol-standard clinical reference views** (AIUM / ISUOG / BSE QA planes). A learner comparing a simulated frame against its paired reference can identify the same landmarks, tissue contrast, spatial relationships, and diagnostic cues — and can toggle progressively from a **Clean** structural view to a **Realistic** artifact-rich scan.

All **previously sealed or frozen ultrasound inputs** (poses, sweep keyframes, tissue profiles, anatomical variants, and Worked packs) are explicitly open to fix when the Vibe-Test Board reveals a better frame, missing structure, obstructed window, or inaccurate clinical presentation.

---

## 2. Settled decisions (2026-12-03, Q1–Q11)

| # | Decision | Settled rule |
| --- | --- | --- |
| **Q1** | **Board denominator** | Organize the Vibe-Test Board around **~45–65 canonical protocol-defined clinical keyframe views** across all 10 exam families (covering normal QA landmarks, key abnormal findings, and all 22 Wave 5 holds, deduplicating repeated views across visits). Start by auditing the existing ~95 repo references (`research/acquired/`, `cases/acquired/`, `cardiac/reference/`) and filling protocol gaps. Each board card links to the exact Worked chapter(s) and/or standalone sweep frame it governs. |
| **Q2** | **Progressive realism toggle** | Ship a **3-step `Clean / Standard / Realistic` toggle** inside the shared ultrasound runtime (`packages/ultrasound-runtime/`), available on both the Workbench Board and the live learner player, orthogonal to the existing **Label Overlay** toggle. `Standard` is the learner default. |
| **Q3** | **4-axis 0–4 B-mode Keyframe Rubric** | Mirror `docs/guides/asset-quality.md`: score each keyframe 0–4 on **Anatomical & Landmark Completeness**, **Plane, Pose & Framing Match**, **Clinical Echogenicity & Contrast**, and **Acoustic Realism & Diagnostic Cues** (target `>= 3` on all 4 axes), plus a separate **Reference Quality** tag (`strong / partial / mismatch / missing`). Record agent ratings and human vibe-test ratings separately and attributably. |
| **Q4** | **Vibe-Test Board home** | Build the iteration comparison board as a **new first-class view in local Ultrasound Workbench** (`sites/workbench/`, `127.0.0.1:8874`), backed by a compact tracked ledger (`records/campaigns/ultrasound-bmode-realism/board.json`) and ignored per-iteration image snapshots under `.artifacts/ultrasound-bmode-board/`. |
| **Q5** | **Reference sourcing & rights** | Prefer openly licensed real clinical scans (**Tier 1 · `real-open`**: CC-BY / CC0 / PMC Open Access / Wikimedia / BSE open sets — publishable with attribution). Allow local-only restricted clinical QA atlases (**Tier 2 · `real-local`** under ignored `.local/`, never published or uploaded to R2) strictly for local Workbench vibe-testing when no good open equivalent exists. |
| **Q6** | **Reconcile first, live runtime first** | (1) Use the verified AssetKit v2 and Wave 2 integration on local `main` as the rollback anchor. (2) Run **Iteration 0 (Baseline Board)** using *current* renders before changing any renderer or mesh code. (3) Focus code/render upgrades on the **live JS Worked runtime + 22 holds** first. Keep superior pre-baked CT rasters where appropriate and defer re-rendering the 28 Python pre-rendered `.webp` standalone sweeps to a final alignment pass after the live look and rubric settle. |
| **Core** | **Core-first simulation architecture** | Build **one reusable base/core B-mode simulation framework** under `packages/ultrasound-runtime/` covering all probe geometries, speckle, speculars, attenuation/TGC, artifacts, and `Clean / Standard / Realistic` presets. **Bespoke per-exam or per-case adaptations** are permitted only with a documented clinical/physics justification (e.g., cardiac phase kinematics, bowel-gas/rib barriers, fetal M-mode). |
| **Q7** | **Imagen fallback guardrails** | Allow **Tier 3 · `synthetic-imagen`** fallback references when neither `real-open` nor `real-local` provides an adequate protocol match (`real-open > real-local > synthetic-imagen`). Badge them visibly as **`Generated Target (Imagen)`** on the Workbench Board, never display them as "Acquired Patient Scans" in public Gallery, store their prompt + protocol landmark checklist, and require human vibe-test approval of the generated target before tuning the simulator to match it. |
| **Q8** | **Autonomy vs. sign-off boundary** | **Agent-autonomous on campaign branch:** core B-mode engine changes, better sweep-frame pairing (e.g. frame 10 vs. 12), adding missing anatomy/variants under ADR 0003, and re-aiming obstructed poses (e.g. Echo intercostal windows) — with every pose, structure, or measurement change explicitly flagged on the Board diff. **Requires human sign-off on Board:** accepting changed clinical measurement readouts, approving score-2 exemptions, retiring a chapter/view, and final canonical reseal / Gallery publication. |
| **Q9** | **Rollout order** | **Iteration 0:** Baseline Board across all 10 families. **Iteration 1:** Core B-mode engine + first hold fixes piloted on **3 probe-type anchor families** — Linear (**Thyroid + Breast**), Curvilinear (**Abdomen + AAA**), Phased (**Cardiac Echo**). **Iterations 2–3:** Scale across **Carotid, Pregnancy, and remaining holds** after human vibe-test approval of Iteration 1 look & rubric. |
| **Q10** | **Compute backend** | Implement the core engine in **deterministic typed-array JS in native scanline space** (with AABB/slab culling in `mesh-slicer.js`) so browsers, Playwright, and headless Node 24 tests run identical deterministic math. Add an optional WebGL2 accelerator only if desktop Chrome exceeds `12 ms` p95 in `Realistic` mode (hard budget `<= 16 ms` p95). |
| **Q11** | **Campaign exit criteria** | Close when every canonical keyframe on the board has a reviewed reference, dual (agent + human) 4-axis ratings, **`>= 3` on all 4 axes** in `Standard` (with `Clean` and `Realistic` verified) or an individually approved score-2 exemption; all **22 Wave 5 holds** are promoted or formally dispositioned; `p95 <= 16 ms`; unchanged-plane calipers hold tolerance; and canonical Worked reseal + full repository/Workbench/Gallery gates pass. |

---

## 3. Core B-mode simulation framework design

### 3.1 Observed gaps in current runtime (`packages/ultrasound-runtime/`)
- **Cartesian-only marching (`mesh-bmode.js:141-198`):** Curvilinear/sector probes (`plane.lensRadiusMm`) march vertical columns instead of radial fan rays, casting vertical shadows instead of diverging fan shadows.
- **Sine-wave background fallback (`mesh-bmode.js:166`):** `authored-background` visits (breast, carotid, all 12 pregnancy visits) evaluate `-25 + 30 * Math.sin(depth * .4 + lateral * .2)`, producing periodic diagonal stripes outside segmented meshes.
- **Single-octave additive noise (`mesh-bmode.js:35-50, 181`):** Uniform `64³` noise added linearly (`+ 60 * noise * material.scatter`) lacks realistic depth-widening Rayleigh/PSF speckle grain.
- **Angle-blind speculars (`mesh-bmode.js:177`):** `id !== anteriorId` highlights strictly 1-pixel vertical transitions, ignoring actual 2D contour normals (`|n · beam|`) and missing natural lateral wall dropout.
- **Fixed attenuation & binary shadows (`mesh-bmode.js:143, 154-160, 173-176`):** Hardcoded `exp(-depth / 215)` across all probe frequencies, hard-black `blocked[col]` cutoff (no clean vs. dirty shadow, no reverberation/A-lines, no edge-refraction shadowing), and posterior enhancement restricted strictly to `tissue === 'simple-cyst'`.
- **Fragmented renderers:** `slicer-registered.js`, Python-emitted `wave5c-slicer-registered.js` and `wave5d-slicer-registered.js`, and standalone `heart-echo.js` / `wave5e-heart-echo.js` duplicate shading, sector clipping, and visibility logic.

### 3.2 Reusable base engine + justified bespoke adaptations
1. **Base core (`packages/ultrasound-runtime/bmode-core.js` + `mesh-slicer.js`):**
   - **Probe-native ray geometry:** Linear parallel rays, curvilinear fan rays from `(0, -lensRadiusMm)`, and phased-array sector rays — all marching in `(ray, range)` polar/scanline space with fast bilinear scan conversion to display canvas.
   - **Coherent 3D-anchored PSF speckle:** Multi-scale 3D scatterers modulated by depth-dependent lateral beamwidth and Rayleigh-like envelope + log compression (dB dynamic range).
   - **Contour-normal specular model:** Extract 2D edge normals from `mesh-slicer.js` loops; weight specular return by `|n · beam|^k` for bright perpendicular interfaces and realistic lateral dropout.
   - **Tissue & probe acoustic library:** Per-probe frequency (`MHz`), tissue attenuation (`dB/cm/MHz`), automatic TGC, realistic multi-layer `authored-background` stroma (subcutaneous fat / fascia / soft tissue), generalized fluid transmission enhancement (cyst, bladder, gallbladder, amniotic fluid, lumen), clean vs. dirty shadowing, decaying reverberation/A-lines (air/gas), and curved-margin edge shadowing.
   - **Three progressive realism presets (`Clean` / `Standard` / `Realistic`):**
     - `Clean`: structural echogenicity + crisp boundaries, minimal speckle/artifacts (fast landmark & pose debugging).
     - `Standard` *(default)*: coherent speckle + angle-dependent speculars + probe-calibrated TGC/attenuation + core diagnostic shadowing/enhancement.
     - `Realistic`: full clinical artifacts (clean/dirty shadows, A-line reverberation, edge refraction, stronger speckle & lateral dropout).
   - **Shared acoustic barrier & Doppler hooks:** Common ray-clearance / obstacle API (ribs, clavicle, calculus, bowel gas) and common lumen-gate Doppler contract shared across Carotid, Abdomen, and Echo.
2. **Bespoke adaptations (explicitly declared per exam/visit with documented reason):**
   - Cardiac phase-driven chamber/valve deformation (`worked-echo.js` / `echo-heart-frame.js`) feeding into the shared phased-array core renderer.
   - Obstetric biometry, CRL dating, and harmonic M-mode overlays (`pregnancy-scan.js`).
   - Pathology-specific overlays (e.g., calcific aortic cusps, retroareolar cyst wall enhancement control, focal thyroid echogenic foci).

---

## 4. B-mode Keyframe Rubric (`docs/guides/bmode-keyframe-rubric.md`, v1)

Score each canonical keyframe pair **0–4** on four axes (target **`>= 3` on every axis**; `0` = required feature absent or contradicted; `1` = defect dominates clinical view; `2` = task possible with distracting defect or incomplete check — requires explicit exemption + reopen condition). Keep **agent** and **human** ratings separately attributable.

| Axis | 3 · Ready for clinical teaching | 4 · Strong clinical equivalence |
| --- | --- | --- |
| **1. Anatomical & Landmark Completeness** | All protocol-required structures, sides, boundaries, and spatial order appear without anatomical contradiction. | Supporting adjacent landmarks and subtle anatomical layers (e.g., capsule, hilum, septum, wall layers) also read accurately against the reference. |
| **2. Plane, Pose & Framing Match** | Scan plane, probe orientation, depth, sector/linear geometry, and chosen sweep frame match the named protocol view. | Keyframe framing, indicator direction, and landmark proportions closely align with the protocol reference without clipping required anatomy. |
| **3. Clinical Echogenicity & Contrast** | Fluid, parenchyma, walls, calcifications, and lesions have clinically accurate relative brightness and boundary readability in both `Clean` and `Standard`. | Fine echotexture contrast (e.g., cortex vs. medulla, cortex vs. hilum, thrombus vs. lumen, myometrium vs. placenta) clearly supports clinical recognition without relying on Label Overlay. |
| **4. Acoustic Realism & Diagnostic Cues** | In `Standard` and `Realistic`, clinically meaningful cues (shadows, enhancement, speckle scale, fan geometry, Doppler/motion cues where required) aid recognition without distracting artifacts. | Progressive `Clean → Standard → Realistic` transition cleanly teaches why the real scan looks the way it does, with realistic beam-angle dropout and artifact placement matching the reference. |

**Separate Reference Quality tag** (prevents bad references from corrupting simulation ratings):
- `strong` — clear standard-protocol scan matching exact view and target landmarks (`real-open` or `real-local`).
- `partial` — usable clinical scan with minor framing/angle/pathology differences documented on the card.
- `mismatch` — wrong plane, poor resolution, or incompatible anatomy (triggers reference replacement before tuning simulation).
- `missing` — no real reference yet; candidate for curation or badged `synthetic-imagen` fallback (`Generated Target (Imagen)`).

---

## 5. Workbench Vibe-Test Board contract

New view in local **Ultrasound Workbench** (`sites/workbench/ultrasound/frontend/bmode-board.html` + `bmode-board.js`), backed by `records/campaigns/ultrasound-bmode-realism/board.json` and per-iteration captures in `.artifacts/ultrasound-bmode-board/iter-<N>/`:

- **Card layout:**
  1. **Left — Reference panel:** Curated image/cine, protocol view name & guideline citation (AIUM / ISUOG / BSE), source tier badge (`Real · Open`, `Real · Local-Only`, or `Generated Target · Imagen`), `Reference Quality` tag, and landmark checklist.
  2. **Center — Simulated panel:** Instant mode switcher (**`Clean` / `Standard` / `Realistic`**), independent **Label Overlay** toggle, **Prev-Iteration ↔ Current-Iteration** flip/diff viewer, and live frame/pose metadata (`visit`, `chapter`, `frame`, `p95 ms`).
  3. **Right — Diagnostics & vibe-test controls:** 3D probe-pose thumbnail, side-by-side **Agent vs. Human** 4-axis scores, quick root-cause triage tags (`bad-ref`, `wrong-frame`, `missing-structure`, `wrong-pose`, `bmode-shading`, `rubric-issue`), notes/exemption box, and **1-click jump to live player** at that exact route & frame to scrub alternatives.
- **Board-level filters & summary:** Filter by exam family, probe type (`linear / curved / phased`), Wave 5 hold status, lowest score axis, `Reference Quality`, or unresolved root-cause tag; top progress bar showing `>= 3` coverage, active exemptions, and remaining holds per iteration.

---

## 6. Inventory of the 22 Wave 5 playback holds (campaign integration)

| Tier | Count | Visits & chapters | Primary fix path |
| --- | ---: | --- | --- |
| **Tier A · Acoustic window, physics & case planes** | **13** | **Echo Normal (10):** `a2c-section`, `rv-inflow-section`, `subcostal-4c-section`, `a4c-doppler-mitral`, `a5c-doppler-lvot`, `a5c-doppler-aortic`, `rv-inflow-color-tricuspid`, `rv-inflow-doppler-tricuspid`, `rv-focused-doppler-tr`, `rv-outflow-doppler-pulmonary`<br>**Abdomen (1):** `abdomen-survey/abd-left-liver`<br>**Pregnancy (2):** `pregnancy-mid-abnormal/biometry-abdomen`, `pregnancy-late-abnormal/fluid` | Unify Echo onto core phased-array engine + chest visibility; qualify unobstructed intercostal poses (flagged for Board sign-off); govern pericardial layers & reduced-fluid / AC plane variants under ADR 0003. |
| **Tier B · Shared Doppler geometry** | **2** | **Abdomen (2):** `abdomen-survey/abd-portal-doppler`, `abdomen-survey/abd-hepatic-vein-doppler` | Shared lumen-gate Doppler engine; bind `s1233` portal vein + govern hepatic-vein geometry in `s1233` frame. |
| **Tier C · Missing / discontinuous donor anatomy** | **7** | **AAA (2):** `iliac-bifurcation` (`aaa-negative`, `aaa-positive`)<br>**Abdomen (4):** `abd-cbd` (×3 visits), `bladder-uvj`<br>**Breast (1):** `axillary-tail-diagnostic` | Preflight against pinned CT/atlas inputs; author/trace governed ADR 0003 structures where supported (`iliac-bifurcation` highest ROI), or record human-approved exemptions where donor-limited. |

---

## 7. Execution sequence & work items

| Phase / Iteration | Work ID | Deliverable | Exit gate / human checkpoint |
| --- | --- | --- | --- |
| **Phase 0 · Reconcile** | *(pre-campaign)* | Integrate the AssetKit v2 cutover and Wave 2 asset changes on local `main`. Create `codex/ultrasound-bmode-campaign` from that verified revision when Iteration 0 starts. | Clean `main` anchor and passing repository gates. |
| **Iteration 0 · Baseline Board & Reference Audit** | `UBM-001` | Write `docs/guides/bmode-keyframe-rubric.md` (v1), curate the ~45–65 canonical protocol keyframe list across all 10 families (auditing existing ~95 repo references + sourcing missing `real-open` / `real-local` / badged `synthetic-imagen` targets), build the Workbench Vibe-Test Board UI, capture **Iteration 0 baseline renders** from current code, and run initial agent 4-axis scoring. | **Human Vibe Test #0:** You inspect the whole baseline board, flag bad references / wrong frames / missing structures / rubric flaws, and approve Iteration 1 targets. |
| **Iteration 1 · Core Framework & 3-Probe Anchor Pilot** | `UBM-002` (core engine)<br>`UBM-003` (Linear: Thyroid & Breast)<br>`UBM-004` (Curvilinear: Abdomen & AAA)<br>`UBM-005` (Phased: Cardiac Echo) | Build the reusable typed-array scanline B-mode core (`Clean / Standard / Realistic` + Label Overlay + AABB/slab culling + shared barrier/Doppler hooks), consolidate Wave 5B/5C/5D/5E runtime overlays onto it, and iterate on poses/frames/structures + holds across the 3 probe-type anchor families (Thyroid/Breast, Abdomen/AAA including `abd-left-liver` & `iliac-bifurcation` & portal/hepatic Doppler, and Cardiac Echo including Echo Normal holds). | **Human Vibe Test #1:** Compare `Iter 0 ↔ Iter 1` across all 3 probe anchors; confirm `Clean / Standard / Realistic` look, `p95 <= 16 ms`, rubric refinement, and sign off on changed poses/readouts. |
| **Iteration 2 · Scale to Carotid, Pregnancy & Remaining Holds** | `UBM-006` | Apply core framework across Carotid + all 12 Pregnancy visits, resolve `biometry-abdomen` and `fluid` holds, execute Tier C missing-anatomy preflights (`abd-cbd`, `bladder-uvj`, `axillary-tail-diagnostic`), and close remaining frame/reference mismatches across all 10 families. | **Human Vibe Test #2:** Full 10-family board review; resolve any remaining exemptions or rubric adjustments. |
| **Iteration 3 · Closeout, Reseal & Optional Standalone Alignment** | `UBM-007` | Canonical Worked reseal across all 32 visits, verify zero unintended caliper regressions, confirm `p95 <= 16 ms`, run all repository + Workbench + Gallery gates, and decide whether to run an optional follow-up pass to align the 28 Python pre-rendered `.webp` standalone sweeps. | **Campaign Sign-Off:** Every board card `>= 3` on all 4 axes (or approved score-2 exemption), all 22 holds closed/dispositioned, gates green, ready for merge & Gallery release rehearsal. |
