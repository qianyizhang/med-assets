import { REPO_BLOB_ROOT } from '../shared/repository-links.js';
import React from 'react';
import { assetUrl, byPath, dentalLayerSheet, heartSlice, oneBreathStoryboard } from './catalog.js';
import { oneBreathPath, tracheaReviewPath } from './airway-data.js';
import { Evidence } from './Evidence.jsx';
import { LessonReviewPlate } from './LessonReviewPlate.jsx';
import { Heading, Link } from './GalleryUI.jsx';
import { cutawayTrachea } from './local-models.js';
import { localView } from './presets.js';
import { Scene } from './Scene.jsx';
import controlSheet from './teaching-inputs/control-review-sheet.jpg';

export const heartSlicePath = 'use-cases/' + heartSlice.id;
export { oneBreathPath };
export const dentalLayersPath = 'use-cases/' + dentalLayerSheet.id;

const source = REPO_BLOB_ROOT;
const heart = 'heart/synthetic-imaging/beating-heart/imaging/';
const breath = 'lessons/one-breath/';
const controls = 'lessons/dental-layer-controls/';

function Plate({ path, displayUrl, title, alt, width, height }) {
  const sourceUrl = source + path;
  return <Evidence witness={{ title, alt, width, height, displayUrl, sourceUrl,
    original: byPath.get(path), fullUrl: displayUrl ? sourceUrl : undefined }} />;
}

export function HeartSlice() {
  return (
    <>
      <Link to="use-cases/systems/cardiovascular">← Cardiovascular</Link>
      <Heading title={heartSlice.title}>Synthetic imaging · Reference frame 1</Heading>
      <p>Locate the left and right ventricles in the color guide, then find the same two chambers and their walls in each grayscale view.</p>
      <div className="ga-pair ga-source-evidence ga-source-evidence-stacked">
        <Plate path={heart + 'start_here_same_slice.png'} title="One plane through an idealized heart"
          alt="The same two ventricular chambers shown in CT-like grayscale, labeled color and MRI-like grayscale"
          width={2100} height={840} />
      </div>
      <p>The three slice displays share the idealized heart geometry at frame 1. Intensities are arbitrary teaching presets. The plate contains no patient scan or phase-varying cine data.</p>
      <a href={source + heart + 'README.md'}>Imaging package and other planes ↗</a>
    </>
  );
}

export function OneBreath() {
  return (
    <>
      <Link to="use-cases/systems/respiratory">← Respiratory</Link>
      <Heading title={<>{oneBreathStoryboard.title} · <span lang="zh">一次呼吸</span></>}>Mechanics → airway route → gas exchange</Heading>
      <p lang="zh">呼吸力学 → 气道路径 → 气体交换</p>
      <ol>
        <li>Diaphragm down → lungs expand · <span lang="zh">膈肌下降 → 肺随之扩张</span></li>
        <li>
          <Link to="use-cases/systems/respiratory?detail=respiratory-route">
            Follow the airway to the terminal cluster · <span lang="zh">沿气道追踪到肺泡簇</span>
          </Link>
        </li>
        <li>O₂: air → blood · CO₂: blood → air · <span lang="zh">氧气进入血液 · 二氧化碳进入肺泡</span></li>
      </ol>
      <LessonReviewPlate
        exportPath="body/breathing/Breathing_Assembly.blend"
        title="Compare expiration and peak inspiration"
      >
        <p>Both poses were sampled from the authored Breathing assembly.</p>
      </LessonReviewPlate>
      <section>
        <h2>Follow the branch from the inside</h2>
        <p>Through the cut wall, follow the trachea into the left main bronchus, on the right in the opening view. The whole-airway views continue to the left lobar branch and enlarged terminal cluster.</p>
        <p lang="zh">从剖开的管壁内沿气管进入左主支气管，初始视图中它在画面右侧。完整气道视图继续显示左侧叶支气管和放大的肺泡簇。</p>
        <Scene initial={localView(cutawayTrachea)} origin={oneBreathPath} />
        <div className="ga-related">
          <a href={assetUrl(cutawayTrachea.exports[0])}>Exact cutaway GLB</a>
          <Link to={tracheaReviewPath}>Compare with the open shell in Airway Review →</Link>
        </div>
      </section>
      <p>The airway cutaway omits smaller branches. The exchange panel is a separate schematic drawn at a different scale. The storyboard supplies no measured physiology or clinical validation.</p>
      <p lang="zh">气道剖切图省略细小分支。气体交换图为独立示意图，非等比例。非定量生理模拟，不代表临床认可。</p>
      <details>
        <summary>Original bilingual storyboard · <span lang="zh">原始双语分镜</span></summary>
        <div className="ga-pair ga-source-evidence ga-source-evidence-stacked">
          <Plate path={breath + 'review/offline-storyboard.png'} title="Original bilingual offline storyboard"
            alt="Three panels show the diaphragm and lungs, the trachea dividing into the two main bronchi, and gas exchange in a separate schematic"
            width={1800} height={930} />
        </div>
      </details>
      <a href={source + breath + 'README.md'}>Original lesson and replay ↗</a>
    </>
  );
}

export function DentalLayers() {
  return (
    <>
      <Link to="use-cases/lessons">← Lessons</Link>
      <Heading title={dentalLayerSheet.title}>FDI 31 · Dental layer controls</Heading>
      <p>Compare the source pose with enamel, dentin and bone isolated in a fixed view.</p>
      <div className="ga-pair ga-source-evidence ga-source-evidence-stacked">
        <Plate path={controls + 'media/control-review-sheet.jpg'} displayUrl={controlSheet}
          title="Original control review sheet"
          alt="Four panels show the prepared FDI 31 specimen in source pose, then with only enamel, only dentin and only bone visible"
          width={1000} height={650} />
      </div>
      <p>Enamel, dentin, pulp and bone are source labels on the SWIRendo prepared T2 specimen. The colors and offsets are editorial. Buccolingual orientation remains unresolved.</p>
      <div className="ga-related">
        <a href={source + controls + 'README.md'}>Original controls, credits and replay ↗</a>
        <Link to="library/swirendo_fdi31/balanced-20261028">Find the Balanced specimen download →</Link>
      </div>
    </>
  );
}
