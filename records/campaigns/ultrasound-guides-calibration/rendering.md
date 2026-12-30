# Phase 3 · Can the renderer recover a real boundary?

[Campaign contract](../ultrasound-guides-calibration.md#operator-contract) · [Current signal model](../../../packages/ultrasound-runtime/volumetric/shaders.js) · [Earlier delivery tests](../ultrasound-guides-repair-campaign/variant-detail.md)

The existing shader already computes angle-dependent reflection from a sampled impedance gradient. Missing information can arise at the surface, grid, beam, propagation or display. Find the first failing step. A sharper contour is only useful if the learner follows the right boundary.

## Matched arms

| Arm | Local samples | Interface estimate |
| --- | --- | --- |
| A | Current regional field | Existing gradient |
| B | Fresh local samples | Same gradient |
| C | Current regional field | Geometric interface on the declared surfaces |
| D | Fresh local samples | Same geometric method as C |

Reproduce A after every comparison. Include repeated coarse labels on the finer lattice, removal at fixed pose, and independent 6.4 and 1.6 mm beam tests. Keep materials, contact, seating, frequency, gain, compensation, display, depth and seed fixed within a contrast. Record the actual native XYZ pitches. Separate within-case comparisons from the normal-versus-variant challenge.

For C and D use actual beam paths through the registered fitted surfaces, tissue on each side, incidence, finite beam support, attenuation and the existing spatial response. Suppress duplicate contributions from the same boundary. Keep diffuse scatter and the original map independent. Record disagreement between a continuous surface and the sampled central label. An image-space outline, a label-derived answer or an off-plane signal fails. Challenge absent interfaces, grazing angles, shadow, occlusion, multiple hits, displaced inputs and identical material on each side.

### P3-01 · Normal neck

**Prompt** · Trace each boundary at the back of the neck through the neighboring sections. Mark where you lose either one.

**Test** · Fresh inputs previously restored all 80 missed beam samples. The membrane still blended with its background. Compare A–D on the same physical cuts, retaining the failed frequency-only condition and G1 control. Isolate the skin, membrane and narrow pocket. Record surface hits, assigned tissues, gradient, received amplitudes, peak widths and visible continuity.

**Decision** · Require two independently located boundaries and no false additional membrane on neighboring or unseen planes. The larger external band must not replace the narrow space. Protect the paired measurements and 275 normal positions. If the source cannot support the distinction, investigate the shell itself with control regeneration for both cases.

### P3-02 · Wider pocket

**Prompt** · Follow the fluid space across the image. Trace both margins and mark any interruption.

**Test** · Compare A–D against the 1.6 mm freshly sampled curve, the bright block remaining with beam alone and the compatible majority field that erased 88 wall centers. Include the center, neighbors, fresh sections and paired normal case. Remove each new contribution separately.

**Decision** · Require a continuous pocket with its curved lower edge, no rectangular intrusion and no invented second line. Readers locating a distorted pocket is insufficient. Verify all 25 variant positions and the untouched normal study. Do not inherit base-case details.

### P3-runtime · Private compatibility and cost

**Question** · Does an offline improvement survive the actual private study and both players within the runtime budget?

**Test** · Test both cases offline first. Advance either independently on a credible masked gain and clean failure controls. Compare original player, private build disabled, enabled case and independent return. Bind the exact engine bytes, fitted surfaces, variant, volume and detail identities. Reject corrupt, missing, stale or wrong-case surfaces. Exercise repeated switches, free motion, launch, Reset, case return and both display layers.

**Decision** · Disabled and unaffected paths must match the original. Require identical intended images in Guides and Scanner, full coverage of affected acquisitions, absence of false reflections, and the [runtime test](integration.md#runtime-and-compatibility). No claim from one screenshot or the tissue map. A costlier tie loses to the simpler working path.

## Transfer only on evidence

### P3-03 · Early spine

**Prompt** · Mark the individual spinal echoes and trace the skin separately.

**Test** · Retain the oblique fine-field comparison and its +0.73 mm failure. Verify distinct source islands. Compare a narrower supported field and the demonstrated boundary method independently against that plane. Inspect the 199 other positions affected by the earlier field.

**Decision** · Preserve separate peaks and skin on fresh offsets and protected neck and limb views. Reject a center-only pass or a transferable method that draws continuous bone where the source has a gap.

### P3-10 · Forearm shafts

**Prompt** · Follow both shafts on successive images and mark any portion you cannot separate.

**Test** · Compare the original 60° and revised 35° approaches, then the boundary method only on confirmed shaft surfaces. Preserve the 2,318 samples shared with chest detail and its priority. Test motion of the second line through the wrist. No unverified bone material substitutions.

**Decision** · Require two continuous traces in grayscale and correct shaft identities. Protect #11, chest, thigh and pelvis in both valve states. A second line supplied only by the map fails.

### P3-05 · Posterior fossa

**Prompt** · Trace the inner contour to both ends and locate the back of the skull.

**Test** · After P2-head, isolate scale and sampling on the identical section. Use the lower window and cut 15 controls. Enter a surface test only where the intended cerebellar edge exists and drops out in the field. A better skull alone is a failure control.

**Decision** · Require both endpoints with the rear outline on the opening and neighbors. Retain the ventricular plane and independent head measurements.

### P3-07 · Profile boundary

**Prompt** · Describe the internal shape and how its margins change as the section moves.

**Test** · Enter only if P0-cavum and P2-head establish the intended partition and actual sampling loss. Keep the profile plane, scale and fluid space. Compare coarse and fresh labels, then the justified local interface change with feature removal.

**Decision** · Reject filling the cavity, drawing a partition unsupported by source, altered head measurements or a lost profile. An unresolved source partition holds this rendering claim.

### P3-loader · Conditional variant delivery

**Question** · Does the curved #02 pocket still require a separate volume of fine samples after the matched arms?

**Test** · Recheck after acquisition and again after P4-17. Require credible #01, #04, #14 and #17 solutions challenged against the wrong answers, demonstrated need for the field, failed simpler delivery and reproducible controls. The owner permits a private comparison before the final #06 ruling if every other condition holds. Record the outstanding ruling explicitly.

**Decision** · Use the [full private variant path](../ultrasound-guides-repair-campaign/variant-detail.md#loader-comparison) only for #02. Preserve validation, packing, variant-local selection, both players, switching, negative fixtures, memory and rollback. No #08 loader. No public format change. Hold the experiment if any other prerequisite fails. Success cannot waive the final severity ruling or selection gate.
