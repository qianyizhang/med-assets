# B-mode simulation pilot: thyroid nodule, right longitudinal view

This experiment renders a reproducible B-mode-like image from the existing authored thyroid teaching geometry. Version 0.2 refines the image texture, tissue hierarchy, superficial layers and scanner-style display against a licensed acquired reference.

## Selected anatomy, pose and FOV

Source: [\`playable-neck-breast.js\`](../ultrasound-sweep/cases/organs/playable-neck-breast.js), using the \`thyroid-nodule\` case and the right longitudinal thyroid view.

| Parameter | Value |
|---|---:|
| Case | \`thyroid-nodule\` |
| View | Right thyroid lobe, longitudinal |
| Image plane | Patient X = -15 mm |
| Image lateral axis | Patient +Z |
| Image depth axis | Patient +Y |
| FOV | 48 mm lateral × 40 mm depth |
| Pixel spacing | 0.15 mm |
| Probe | Linear, 12 MHz |
| Aperture / focus | 38 mm / 22 mm |
| Seed | 42 |
| Output | 320 × 267 grayscale pixels |

The plane intersects the existing right thyroid lobe and hypoechoic nodule. Geometry remains sourced from the existing teaching case; it is not redrawn from the reference image.

## Visual reference

The qualitative appearance target is [Thyroid ultrasound 110322134324 1347260.jpg](https://commons.wikimedia.org/wiki/File:Thyroid_ultrasound_110322134324_1347260.jpg), an acquired longitudinal thyroid-nodule image by **Nevit Dilmen**, published under **CC BY-SA 3.0**. The reference shows a 12 MHz linear-probe image.

![Licensed acquired thyroid ultrasound reference](https://upload.wikimedia.org/wikipedia/commons/9/99/Thyroid_ultrasound_110322134324_1347260.jpg)

Attribution: © Nevit Dilmen, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Thyroid_ultrasound_110322134324_1347260.jpg), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

The reference is used only to guide qualitative appearance and viewport layout. Its pixels are not copied, sampled as a texture, used as training data or composited into the generated image. Machine-readable provenance and use limitations are in [references/thyroid-nodule.json](references/thyroid-nodule.json).

## Refined rendering result

**Scanner-style display**

![v0.2 thyroid B-mode display](results/thyroid-right-long-nodule/display-v0.2-preview.webp)

**Raw B-mode image**

![v0.2 raw B-mode pixels](results/thyroid-right-long-nodule/bmode-v0.2-preview.webp)

The original [v0.1 preview](results/thyroid-right-long-nodule/bmode-preview.png) is retained for comparison. The v0.2 output is independently rendered from the same anatomical scene with the revised engine.

## What changed in v0.2

- Replaced the previous broad lateral blur with a short anisotropic coherence kernel, producing finer speckle.
- Kept the stochastic field locked to patient-space coordinates so nearby views share a stable scatter realization.
- Added separate effective scattering and attenuation profiles for skin, fat, muscle, thyroid, nodule and background.
- Added layered near-field echoes, subcutaneous fascia and a darker strap-muscle layer.
- Made interface echoes depend on impedance contrast and interface orientation rather than drawing a bright outline at every label boundary.
- Added a restrained posterior thyroid capsule response and low-contrast intrathyroidal texture.
- Removed the artificial posterior-enhancement effect from the solid nodule. Enhancement is appropriate to selected low-attenuation fluid scenarios, not a generic solid-nodule effect.
- Added a scanner-style display export with black surround, depth ruler, grayscale bar and acquisition metadata. The raw B-mode pixels remain separately available.

The renderer is still an educational approximation. The 2D complex speckle field and PSF are not generated from calibrated transducer element RF signals.

## Evaluation

Run from the repository root:

\`\`\`sh
uv venv --python 3.12 .work/venv
uv pip install --python .work/venv/bin/python -r experiments/ultrasound-simulation/requirements.txt
PYTHONPATH=src .work/venv/bin/python experiments/ultrasound-simulation/render_thyroid.py
PYTHONPATH=src .work/venv/bin/python -m pytest -q src/ultrasound_sim/tests/test_renderer.py
\`\`\`

The current deterministic smoke evaluation reports:

| ROI / metric | Result |
|---|---:|
| Mean strap-muscle display intensity | 105.36 |
| Mean thyroid display intensity | 142.93 |
| Mean nodule display intensity | 112.87 |
| Nodule / thyroid intensity ratio | 0.7897 |
| Thyroid / muscle intensity ratio | 1.3566 |
| Thyroid envelope coefficient of variation | 0.7256 |
| Nodule envelope coefficient of variation | 0.6619 |

The eight local renderer tests cover deterministic replay, seed variation, anatomy labels, tissue intensity hierarchy, gain response, configuration loading and display export. These checks establish internal behavior, not agreement with a calibrated acoustic reference or clinical performance.

The full grayscale output and provenance are generated under \`results/thyroid-right-long-nodule/\` when the runner executes. The committed preview is a compact WebP derivative for review.

## Limitations

- The source anatomy is an authored ellipsoid teaching scene, not a patient-specific segmented thyroid surface. Its regular gland contour is a visible geometry limitation.
- Skin and subcutaneous layers are procedural additions because they are not present in the source scene.
- Effective scattering, attenuation and display parameters are illustrative; they are not calibrated tissue measurements.
- The renderer does not model RF channel data, element delays, full-wave propagation, refraction, nonlinear effects, harmonic imaging or Doppler.
- No sonographer review or clinical validation is claimed.
- A single acquired reference image cannot provide pixel-aligned ground truth. Similarity metrics such as SSIM/PSNR would not establish acoustic authenticity.

## Next refinements

1. Replace the analytic ellipsoid slice with the repository's registered thyroid and nodule mesh/segmentation inputs when their LFS payloads are hydrated and their coordinate registration is verified.
2. Add point-target, cyst and layered-tissue phantoms with measured resolution and contrast metrics.
3. Compare the native PSF against Field II/MUST or k-Wave reference simulations.
4. Obtain blinded sonographer review of tissue hierarchy, nodule appearance and artifact plausibility before promoting any output to maintained teaching content.
