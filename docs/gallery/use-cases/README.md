# Gallery Use Cases

Start from a learner question. Use the [collection index](../../../sites/anatomy-gallery/app/src/content/gallery/UseCases.jsx) for published entry points, the [study catalog](../../../sites/anatomy-gallery/app/src/content/gallery/catalog.js) for ordered stops and [teaching checks](../../../reviews/teaching-assessments/use-case-checks.json) for historical observations. They predate the current release and do not measure its coverage.

[Body Systems](body-systems.md) owns assembly navigation and linked lessons. [Ultrasound Guides](../../ultrasound/README.md) owns the regional study. The [earlier tours](../../ultrasound/frozen-tours.md) require the [archived Development launcher](../../../sites/workbench/README.md#historical-playback) and its original private inputs.

## Collection pages

For a substantial collection, preserve the selected lesson and stop when switching between **Teaching** and **Development**. The earlier **Lessons** index remains available by bookmark. Use the [discovery rules](../design.md#finding-a-model-or-lesson) for Home and Use Cases.

- **Teaching** leads from a question through an authored sequence to an observable learner action.
- **Development** ties a real gap to the exact revision, parts, caveats and decisive evidence. Replace resolved entries with their findings under [retention](../../WORKFLOW.md#retention).

## Lesson checks

### Head and neck

In [salivary practice](../../../sites/anatomy-gallery/app/src/content/gallery/salivary-tasks.js), locate three gland pairs with and without the jaw and oral floor. Trace the supported left parotid duct against the masseter, then isolate it. Keep the excluded submandibular crossing in the [source comparison](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/AG-GAL-030-salivary-part-lessons.md). Return from either language of Oral spaces to the originating stop. Its [2D approval](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-016-integrate-retained-teaching.md) excludes the rejected 3D reconstruction.

### Regional locators

Keep [regional plates](../../../sites/anatomy-gallery/app/src/content/gallery/teaching-data.js) at their reviewed dimensions. The arch and vein use separate sources. Keep the brainstem front comparison and links to other views. The [ovary lesson](../../../lessons/ovary-tubal-context/README.md) must return to either originating collection. Mark the frame and scale change and offer the original contours.

### Pathway diagrams

Follow the [figure bindings](../../../sites/anatomy-gallery/app/src/content/gallery/pathway-data.js) for English and Chinese. Return to the originating assembly or detail. Keep the outlined [testis vectors](../../../diagrams/testis_pathway/exports/r02/README.md). For [biliary](../../../diagrams/biliary_pathway/exports/r01/README.md), [urinary](../../../diagrams/urinary_outflow/exports/r01/README.md) and locator plates, use lossless WebP with the original PNG fallback. Preserve teaching cues, scale, limits, sources and review links if images fail.

For [lymph](../../../models/lymph-collecting-routes/source-context-refined-r01/README.md), preserve all seven routes in matched views. Start static, including under reduced motion. Check the selected thoracic direction overlay against the original projection and cap masks.

### Dental arch identification

Check the [selector](../../../lessons/arch-identification/README.md) in both languages. A learner can identify the crown, FDI number, arch and patient’s side. Arrow keys follow screen order. Home and End reach the endpoints. Preserve each arch’s selection across switches and keep covered numbers, credits and limits available if the image fails.

### Historical studies

The [dental archive](https://github.com/qianyizhang/med-assets/tree/27612d5e/sites/anatomy-gallery/app/src/content/gallery/Archive.jsx)
combined film experiments with specimen shot studies. Keep the [dental layer comparison sheet](../../../lessons/dental-layer-controls/README.md)
and arch exercise available directly in Lessons. Retain films and subtitles for private recovery only.

The [kidney trial](../../../reviews/kidney_left/2026-10-30-location-prototype/README.md) closed. Use [AssetKit](../../../src/assetkit/README.md#quickstart) for inventory and the [v10 rehearsal](../../../sites/anatomy-gallery/README.md#replay-frozen-v10) for the dated Model Survey.

## Shared lesson requirements

Fold short activities into an existing stop when they answer the same question. Give a substantial sequence its own page or collection.

Move from the overall assembly to an asset or part when those scales answer the lesson question. At each stop, identify the target, its neighbors and deliberate changes in color, visibility or scale. Use continuous zoom where the detail has a known position and scale in the overview. For separately sourced details, show a regional locator and then a labeled view with its own frame and scale. Mark unknown scale explicitly.

Use the shared scene and a scene preset for an interactive 3D stop. Let the lesson control the sequence or interaction and pass the corresponding state into the scene. Static diagrams, sections and video can stand alone. Keep a poster and caption for an unavailable interactive scene. Pin the exact asset revision. When the [Library](../asset-library.md) recommendation changes, offer a [comparison](../README.md#compare) in the lesson's camera, colors and part selection. Adoption remains the lesson author's decision.

### Practising an anatomical relationship

Open with a question and an unlabelled view. Let the learner point, switch layers and reveal a labelled answer. Keep the point, frame, camera and scale across matched layers, including the learner's rotation and zoom in 3D. Supply a matched still for each layer and keep the point and answer state within the visit. See the [right-arm and pelvic examples](body-systems.md#linked-lessons).

## Develop a use case

1. Put the audience, question, proposed outcome and open decisions in the collection brief. Agree on what a learner should be able to do.
2. Prototype the decisions that would change the journey. Update the brief with the chosen progression and the evidence a learner needs at each stop.
3. Build one representative stop with the intended assets in the ordinary Gallery. Exercise the learner action and the fallback. Record specific page or asset gaps against the exact views that exposed them.
4. Fix the gaps with their owners, then repeat the same learner action. Keep the teaching scope current and replace resolved Development entries with links to the resulting finding when it still informs the collection.

See the [Gallery authoring entry points](../README.md#author-a-gallery-entry) and [repository verification gates](../../WORKFLOW.md#verification).
