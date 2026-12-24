# Wave 5C directional Doppler pretrial

The two saved frame-14 probes use exact governed s1127-derived teaching meshes. Distal right CCA uses the patent trunk below the authored branches. Proximal right ICA uses the posterior residual lumen beside the authored eccentric plaque. Probe pose, gate center and flow tangent share the s1127 voxel frame. They come from transverse polygon area centroids of the same packed lumen export. A separate triangle-plane intersection checks the two ends of the gate's axial lumen chord. [Packed mesh owner](../../../../../models/carotid_bifurcation_s1127/README.md) · Independent geometry inputs (`doppler-geometry.json`, historical)

| Saved probe | Direction relative to probe | Modeled PSV / EDV |
| --- | --- | --- |
| Distal right CCA | Away at 58° | 72 / 16 cm/s |
| Proximal right ICA plaque window | Toward at 58° | 207 / 67 cm/s |

The shared Doppler routine samples the illustrative waveform envelopes using the actual pose beam and lumen tangent. The signal retains the original authored peak and end-diastolic anchors. Color is clipped to the visible lumen inside the color box and excludes the plaque and obscured pixels. The readout reports the modeled envelope or the reason velocity was withheld. An aliased trace remains visible as a demonstration while its measurements stay unavailable. The color-only path shares the scope checks and emits no PW measurements. [Signal implementation](wave5c-doppler.js) · Paired browser evidence (`browser-review.json`, historical)

Both chapter declarations propose scoped signal-measurement and procedural-motion exceptions for lead decision. Source anatomy, illustrative probe placement and simulated flow have separate evidence. The pilot leaves bilateral frame adoption and diagnostic grading open. It also holds the ICA/CCA ratio, since these readings belong to different worked visits. A separate same-visit synthetic fixture checks that the existing helper uses the highest ipsilateral ICA sample and withholds an incomplete ratio. [CCA declaration](visit.json) · [ICA declaration](../carotid-plaque/visit.json)

## Replay

Run the authoring script from the repository root with the study's pinned NumPy, SciPy and scikit-image dependencies. The script verifies the exact mesh exports and original authored waveform anchors. It writes both compact declarations and the bundle evidence. The pretrial assembler mounts the two visits over the verified Wave 5B seal. Pass the selected candidate root, geometry evidence and a fresh output path to the browser witness. [Authoring script](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/pretrial_visits/carotid-normal/author.py) · [Browser witness](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/pretrial_visits/carotid-normal/browser.mjs) · [Pretrial assembler](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/pretrial.py)
