# Cardiac Atlas — portable heartbeat edition

## What changed
The prior GLBs were end-diastolic static snapshots. These files carry an actual `CardiacCycle_75BPM` glTF animation clip (0.8 seconds), baked from the original authored continuous controls, with independently timed atrial contraction, ventricular shortening/torsion, AV and semilunar leaflet movement, and AV chordae tracking. No whole-heart scale animation is used.

- `Heart_Clinical_Animated.glb`: full heart, clinical teaching colors.
- `Heart_Cutaway_Animated.glb`: anterior teaching section, same synchronized cycle.
- `Cardiac_Atlas_Animated_Source.blend`: original editable driver/shape-key source and packed texture maps. Four main controls remain on `HEART CONTROL • material + cutaway + pulse`; native tissue, clinical and transparent presets remain. Timeline 1–25 at 30fps. The export recipe is embedded as a Blender text block.

For the focused comparison of ventricular contour and the fixed aorta, open the [wall-motion teaching edition](exports/wall-motion-r01/README.md). The controls and structure inventory below describe the complete atlas.

## Playback
One cycle = frames 1–25 native = seconds 0–0.8 GLB. Loop with an animation mixer. Phase = clip time / 0.8. Changing playback speed changes educational playback rate, not the anatomical model. Play/pause and scrub refer to this clip.

| Phase | Native frame | Authored event |
|---|---:|---|
| 0 | 1 | End-diastolic reference; atrial contraction begins |
| 0.0833 | 3 | Atrial contraction peak |
| 0.1667 | 5 | AV valves closed |
| 0.2083 | 6 | Semilunar valves open |
| 0.375–0.4583 | 10–12 | Ventricular contraction peak |
| 0.4583 | 12 | Semilunar valves closed |
| 0.5417 | 14 | AV valves reopened |
| 0.7083 | 18 | Ventricular deformation returned to relaxed state |
| 1 | 25 | Exact loop closure |

These are schematic timing choices, not measured patient physiology. Phases overlap and interpolation is smooth. Reference imaging remains a static end-diastolic dataset; it must not be portrayed as time-resolved matched imaging.

## Units and coordinates
GLB world coordinates are metres, with a scene-root factor 0.025 applied to native geometry. +X is patient left, +Y superior, +Z anterior. Keep the root transform. No external file is required by a GLB.

## Reproduce
[Restore the animated source](../../transport/README.md#editable-blender-sources) (`imported-blender-sources-04`). With Blender 4.3.2, run `blender -b Cardiac_Atlas_Animated_Source.blend -P export_animated.py`, then `python validate_glb.py`. The recipe samples the original rig at every native frame, removes export-only drivers, bakes topology-preserving leaflet modifiers on every morph target, writes linear weight tracks, selects full/cutaway geometry, and exports glTF SCENE animation. The validator adds the explicit metre root and common clip name and verifies track range/duration/loop closure. It is idempotent for already scaled exports.

## Verification
`GLB_VALIDATION.json`: clip count, duration, animated node counts, nonconstant weights, exact endpoint closure, nonzero vertex deltas, self-contained resources, hashes.
`BLENDER_ROUNDTRIP_QA.json`: independently imports each delivered GLB into a fresh Blender scene and measures deformed world-space vertices over playback, including chamber walls and both valve types.
Browser playback and controls are verified separately by the Site integration owner.

## Limits
Procedural educational idealization, not patient-specific, diagnostic, biomechanical, CFD, or clinical validation. Anatomy and junctions are simplified. Blue is a teaching convention for circulation categories, not literal blood color. This update preserves the source deformation recipe rather than asserting physiological accuracy. Tissue maps cover four complete walls, not every small structure. Cutaway is a presentation section. See original asset documentation for detailed anatomy and source scope.

## Historical Tissue edition

The Clinical and Cutaway clips retain the motion. The issued Tissue variant
applied four wall materials to that same cycle. The original validation
reports cover all three. The current exporter, validator and Blender
round-trip check cover Clinical and Cutaway only.

From the repository root, recover the issued Tissue file into the verified
delivery cache with

```sh
uv run python transport/tools/fetch_asset.py heart/Cardiac_Atlas_Animated/Heart_Tissue_Animated.glb --recovery
```

The [original material recipe](https://github.com/qianyizhang/med-assets/tree/3ab8a616/heart/Cardiac_Atlas_Animated)
reproduced the 14,657,880-byte download exactly before retirement. Preserve
the clinical source, native controls and static PBR donor for their independent uses.
