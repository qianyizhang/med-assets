# Workbench requirement illustrations

The workbench uses one ImageGen thumbnail per wholly missing asset. The gallbladder wall has a separate context illustration for the paired inspection demo. All eight images were generated with the built-in ImageGen tool and resized to WebP for local display. Use the visible AI label and the caption from the [illustration registry](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/sites/workbench/ultrasound/frontend/assets-illustrations.js) wherever these images appear. The neck-space illustration resembles a scan and is synthetic.

## Generation prompts

Each prompt combines its prefix and subject.

**A** A single clean educational medical illustration on warm ivory, textbook cutaway, no lettering or symbols or embedded text. Muted natural colors, the requested structure emphasized in warm amber, centered with generous margins, legible at small thumbnail scale. For an illustration of anatomy requested for future 3D work.

**B** Paint ONE hand-rendered, full-color medical atlas spot illustration on warm ivory paper. SINGLE object, centered, NO text anywhere, NO letters, no diagrams with captions, no callout lines. Clean colored-pencil and gouache, muted terracotta and cream, flat even daylight, soft modeling of surfaces, a restrained teal highlight for relevant structures. This is artwork for a concept thumbnail, not a medical scan. NEVER show grayscale sonography, pixels, a black field, calipers, measurement scales, a monitor, overlays, legends or any typographic labeling.

| File | Prefix | Subject |
| --- | --- | --- |
| gallbladder-wall.webp | A | Longitudinal cutaway through a pear-shaped gallbladder. Highlight ONLY its thin continuous wall in amber around a cool dark-green homogeneous bile-filled lumen. Show a narrow neck and small adjoining cystic duct. No stone. |
| mobile-calculus.webp | A | Cutaway of gallbladder with a single faceted golden calculus resting dependently within the dark green bile-filled cavity. Show the thin wall and neck for context. |
| hepatic-vein.webp | A | Transparent liver showing the right, middle and left hepatic veins draining into the posterior inferior vena cava. Emphasize the hepatic veins and their confluence, differentiate from portal circulation. |
| right-hydronephrosis.webp | A | Frontal cutaway of a right kidney, clearly showing continuous enlarged renal pelvis and expanded upper and lower calyces connecting to proximal ureter. Emphasize the dilated collecting system, keep cortex visible. |
| pancreatic-limited-window.webp | A | Side cross-section of upper abdomen, a gas-containing bowel loop lying anterior to the pancreas. Highlight the gas–tissue boundary in the loop nearest the abdominal wall, indicate the obscured pancreas behind it with muted shading. No ultrasound instrument or B-mode simulation. |
| thyroid-suspicious-nodule.webp | B | Gross anatomy of the butterfly-shaped thyroid gland, viewed from in front, with a cutaway of the anatomical right lobe at viewer left. In the red-brown tissue a single irregular solid nodule has a handful of small light-yellow punctate foci. |
| right-tubal-ectopic-complex.webp | B | An isolated unfurled right fallopian tube in continuity with the right uterine horn, a small cutaway reveals a round fluid-filled sac nestled in the distal tube containing a tiny yolk sac. The nearby ovary below is separate from the sac; fimbriae near the ovary. |
| increased-nuchal-translucency.webp | A | First trimester fetal profile showing an enlarged fluid space in the posterior neck between skin and soft tissues, in translucent cool blue with a delicate amber boundary. Show a distinct thin amnion outside and clearly separate from posterior neck skin. Tight profile crop with head, shoulders and neck. |
