# B-mode simulation pilot: thyroid nodule, right longitudinal view

This experiment is the first executable slice of \`ultrasound_sim\`. It uses the existing
authored thyroid teaching geometry as input and renders a reproducible B-mode-like image
for a specified probe plane and field of view.

## Source anatomy and selected view

Source: [\`playable-neck-breast.js\`](../ultrasound-sweep/cases/organs/playable-neck-breast.js),
specifically \`thyroidVolume()\` and \`thyroidChapters()\` for the \`thyroid-nodule\` case.

The source primitives are preserved in [\`configs/thyroid-nodule-long.json\`](configs/thyroid-nodule-long.json)
with their original patient-space centers and radii. The selected acquisition is:

| Parameter | Value |
|---|---:|
| Case | \`thyroid-nodule\` |
| View | Right thyroid lobe, longitudinal |
| Image plane | Patient X = -15 mm |
| Image lateral axis | Patient +Z |
| Image depth axis | Patient +Y |
| Field of view | 40 mm lateral × 46 mm depth |
| Pixel spacing | 0.15 mm |
| Probe | Linear, 10 MHz center frequency |
| Aperture / focus | 38 mm / 22 mm |
| Seed | 42 |
| Output | 267 × 307 grayscale pixels |

The plane intersects the right thyroid lobe and the existing hypoechoic nodule
(center \`[-15, 20, -8]\` mm; radii \`[4, 5.5, 7]\` mm). The renderer adds a superficial
near-field layer for image formation; this layer is explicitly not part of the source
anatomical geometry.

## Run

From the repository root:

\`\`\`sh
uv venv --python 3.12 .work/venv
uv pip install --python .work/venv/bin/python -r experiments/ultrasound-simulation/requirements.txt
PYTHONPATH=src .work/venv/bin/python experiments/ultrasound-simulation/render_thyroid.py
PYTHONPATH=src .work/venv/bin/python -m pytest -q src/ultrasound_sim/tests/test_renderer.py
\`\`\`

The renderer writes \`bmode.png\`, \`segmentation.npy\`, \`metadata.json\`, and \`metrics.json\`
under \`results/thyroid-right-long-nodule/\`.

## Rendered result

![Simulated right thyroid lobe longitudinal B-mode](results/thyroid-right-long-nodule/bmode-preview.png)

The committed preview is palette-quantized for compact repository storage. Re-running
the renderer writes the full 8-bit grayscale \`bmode.png\`; benchmark hashes refer to
that full-resolution grayscale pixel array.

The saved run reports a mean displayed intensity of 49.044 in the nodule ROI and
69.565 in the surrounding thyroid-label ROI (ratio 0.705). These are renderer
smoke measurements, not calibrated acoustic contrast values.

## What this renderer does

- Builds a 2D label map by intersecting the source analytic ellipsoids with the declared
  image plane.
- Generates a deterministic complex stochastic field from quantized patient-space
  coordinates and applies a spatially correlated point-spread approximation.
- Assigns tissue-dependent effective backscatter amplitudes.
- Adds echoes at label transitions.
- Applies depth-dependent two-way attenuation.
- Applies focal gain and log compression to produce an 8-bit grayscale image.

## Limitations

This is a **native approximate educational renderer**, not an RF simulator or a full-wave
acoustic solver. It does not currently model calibrated transducer element delays,
refraction, heterogeneous wave propagation, nonlinear effects, harmonic imaging,
Doppler, or patient-specific acoustic properties. The current PSF is a simplified
depth-dependent smoothing model. Material values are illustrative effective parameters,
not validated measurements.

The benchmark metrics are smoke checks for reproducibility and expected qualitative
behavior. They do not establish clinical fidelity or quantitative acoustic calibration.
No clinical diagnostic claim is made. The output is a development artifact and should
not be promoted as a clinically validated reference image.

## Next engineering steps

1. Replace the depth-varying smoothing approximation with an explicit, calibrated 2D
   beam/PSF model and measure point-target FWHM.
2. Make scatterer density and amplitude parameters independently controllable.
3. Add cyst, layered-medium, and bone-shadow phantom scenes.
4. Compare selected point-target and layered-medium cases against Field II/MUST or k-Wave.
5. Add a shared anatomy interchange format so the Gallery and Python renderer consume
   one source of geometry rather than duplicating authored primitives.
