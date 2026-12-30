---
description: Evaluate reversible assembly calibration independently of anatomy, file format and renderer.
scope: AssetKit registered assemblies
status: experimental
last_update: 2026-12-29
document_class: coordination
---

# AssetKit assembly calibration

This experimental library proposes fits for offline evaluation. The standard study builder does not apply them.

**Can a caller find a smaller, defensible change without losing a required connection?** Return a reviewable proposal and its limits. The consumer owns the anatomy and decides whether to bake it. No automatic write to an export, package, teaching assessment or selection.

[Implementation and limits](../../src/assetkit/README.md#propose-an-assembly-fit) · [Measured results](ultrasound-guides-calibration/results.md#registered-assemblies) · [Existing evidence readers](../../src/assetkit/README.md#check-a-registered-assembly) · [Frame contracts](../../src/assetkit/DESIGN.md#record-contract) · [First consumer](ultrasound-guides-calibration/sources.md#phase-2) · [Trial procedure](ultrasound-guides-calibration.md#operator-contract)

## Boundary to test

| Owner | Input or responsibility |
| --- | --- |
| Assembly package | Exact source and export identities, registration evidence, units, axes, part identity, case or pose membership, lawful motion, independent dimensional bounds, attachment sites, protected measurements and expected relationships. |
| Optional AssetKit scientific module | Work on normalized copies in one explicit metric frame. Validate the declarations, generate a deterministic bounded set of supported transformations, evaluate every affected rule, rank admissible results and explain failure. No dependency on Guides, a particular anatomy, Blender, a browser or an installed study. |
| Measurement adapters | Use [solid intersection](../../src/assetkit/solids.py) for valid closed inputs, declared point or seam distances for named joins, and [independent occupancy](../../src/assetkit/occupancy.py) when a lattice exists. Keep unavailable observations explicit. No artificial closure of an open surface. |
| Consumer | Recompute actual loaded relationships using [the comparator](../../src/assetkit/anatomy/relationships.py) where applicable. Rebuild its field, render if relevant, check affected uses and accept or reject a specific fit. Geometry cannot confer teaching credit. |

The transformation belongs to the assembly recipe. Keep the source, transform chain and fitted result separately identifiable. Declare a new geometry revision when a fit changes exported shape. Convert metres, axes and voxel transforms once at the boundary. Reject a mixed subject or missing transform. Do not require a voxel grid for a surface-only task.

## Allowed motion and objective

- Freeze the movable part, linked group or supported segment, pivot and basis. Protect fixed landmarks and derivative layers. Test rigid motion, a bounded smooth taper, and separately supported scale. No freehand vertex fitting, inferred scale from a gap, unit changes disguised as scaling, connectivity edits or implicit endpoint motion.
- Support uniform and independent axis factors. Identity is the default. Require evidence and a positive range for each changed axis. A range can justify a bounded trial if there is no exact target. Freeze the selection rule before testing. Compare motion alone, uniform scale, per-axis scale and their interactions with motion. Check aspect ratios, thickness, linked shells, orientation, local collapse and distortion. Keep any stricter task-specific fixed dimension.
- Evaluate the no-op first. Reject a lost join, worse enforced pair, wrong identity, broken bound or deformation invalidating the geometry. Evaluate every case and state independently. Keep changes to seams, locations, visibility and uncertain relationships open for review. No weighted average can cancel a new failure.
- Among feasible options minimize the affected uses and movable set, then movement and distortion under a stated tie-break. Report the scope actually searched. Distinguish a proven contradiction, an exhausted finite search, an invalid declaration and unmeasurable evidence. No universal separation distance.
- Emit original and proposed identities, declared variables, transform in the caller's frame, per-rule before and after measures and units, rejected options, changed sites, movement, unresolved constraints and reproducible return. Retain the original unchanged when no proposal qualifies.

## Experiments

### P2-core · Reusable constraint evaluation

**Question** · Can a caller with no Guides data preserve attachments while clearing a forbidden contact?

**Test** · A is immutable geometry. B applies bounded motion with fixed attachment sites. C tests supported scale. D combines them. Include linked inner and outer layers, containment, allowed overlap, off-target intrusion, independently sampled masks and a true no-op. Withhold a different transform. Include nonfinite or mismatched inputs, unsupported scale, inverted shape, movement of a fixed site, an impossible fit, and a lower total error that worsens a sibling.

**Decision** · Require deterministic proposals and return, correct dispositions on synthetic positive and failure controls, unchanged inputs and independent per-case evidence. Verify the ordinary AssetKit import without the scientific extras. Keep reproducible small tests in the repository. Private assets stay out of routine CI.

### P2-joins · A second consumer

**Question** · Can the same interface recover a displaced segment in the [urinary-junctions assembly](../../assemblies/urinary-junctions/r01/README.md) with no scanner, tissue IDs or voxel field?

**Test** · Bind the [ten anchors](../../assemblies/urinary-junctions/r01/junctions.json), original GLB and named surfaces. A is the untouched reference. In a disposable copy displace a segment, recover both ends under the permitted motion, and repeat with bounds that exclude the recovery. Include a unit mismatch. Round-trip through the consumer's actual coordinate frame. Avoid the schematic inset.

**Decision** · The [existing independent checker](../../assemblies/urinary-junctions/r01/check.py) expects both surfaces at each anchor within 0.00005 m (0.05 mm). Require the perturbed control to fail, all ten restored joins to pass, the contradictory request to remain unsatisfied and the source hash to stay fixed. A rigid inverse supplied as the answer is insufficient. This establishes reusable placement behavior only.

The Guides transfer tests are [G1, G3, G6, G2 and the linked head](ultrasound-guides-calibration/sources.md#phase-2). Compare the search to the earlier hand fits. Retain the simpler manual solution if the calibrator loses evidence, increases collateral change or cannot express that movement. A registered study audit consumes baked data. Use the source readers before baking and rerun the independent audit after baking.
