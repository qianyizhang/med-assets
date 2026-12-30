# First admission review · 27 Dec 2026

**Keep all 35 inputs for the named films. Restrict the pancreas to exterior
orientation.** AssetKit records maintained r01 inputs and provisional Bio OS
uses. This technical and visual review grants no Gallery selection, clinical
approval or evidence of learning gains.

[Ledger](README.md) · [Original and updated views](pilot.webp) · [Decision log](choices.md)

## Scope and controls

Codex led the comparison. Separate read-only reviewers checked geometry,
film views and cross-repository bindings, then repeated the checks after
revision. The control paired [Bio OS before adoption](https://github.com/qianyizhang/bio-os/tree/36829c28351a76dfdd0c731ab6c359269fdb15a1)
with the local med-assets checkpoint `c44c0caa2ef860aecd868e14b9ce4c3f3f2aa4ef`.
For public replay, [med-assets at 10fd3b3a](https://github.com/qianyizhang/med-assets/tree/10fd3b3a216de7afcb6cef37b98076cb6c3651a7)
has identical `models/` and `assemblies/` trees. [Bio OS PR #1](https://github.com/qianyizhang/bio-os/pull/1)
preserves both film revisions and the [matched views](https://github.com/qianyizhang/bio-os/pull/1/artifacts/1).
The updated
[Bio OS source](https://github.com/qianyizhang/bio-os/tree/9d56f4385e3a3e7ee117e7cf6dd736c7f947a530)
uses the exact [selection](selection.json) in this revision. Its rows identify
every export, version, reader and byte pin. The three package records bind the
35 saved inspection pairs to their exports. Some pairs show selected parts
only. Read their captions before inferring coverage.

Compare the standalone files at the indicated seconds in clean cinema mode.
The sheet pairs actual Chrome renders at 1040 × 650, with the same cut,
lighting and time. The islet camera alignment, cell fit and vessel path
changed. The mitochondrial rim and ATP colors changed deliberately. Small
overviews show the whole context at separate times. Colors, cutaways and
enlargements are illustrative.

| Identity | SHA-256 |
| --- | --- |
| Selection and consumer lock | `dfcc63e090313ad7131dd23c2e21ab847b6c0a42f01ede01161e34b2a828f346` |
| [Comparison](pilot.webp) | `4e54b8261ffce388b875f47a6784a9d9506bfdeee9a45b275095898d0fc3ee04` |
| What Is Life viewing ZIP | `e723eae4d44a1272f8aedd00b20a89a2aaa728491d2dbf43f5bb9d5a3724e8a9` |

## Pilot decisions

Scores follow the [existing anchors](../../docs/guides/asset-quality.md#score-four-axes)
for fidelity, form, readability and economy, in that order. These apply to
the following tasks in the composed scenes. The underlying eligibility of
each source remains unchanged.

### Locate the gland and follow the same islet · 3 / 2 / 3 / 4

- **Fidelity.** All seven [s1233 parts](../../assemblies/s1233-abdomen/asset.record.json)
  retained the donor frame and winding within 0.005 mm per stored coordinate.
  Decoding reproduced the original 28,700 triangles. The recess, duct,
  vessel paths and change in scale are authored.
- **Form exception.** Carry forward the [r02 orientation decision](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md).
  The raw-label contour test still fails. Extra subdivision softened the
  outline without resolving the corrugated inner border. In Meal at 82 s
  an oblique view can make the neck look interrupted. Reject contour tracing,
  measurements, intrinsic islet location or duct continuity. Reopen on a
  revised donor, different framing or a task requiring that boundary.
- **Readability.** At 42–52 s in The sugar thermostat the vessel stays with
  the same cell cluster. The initial dissolve doubled the outline. Match
  camera pose, scale and vessel clock across the two scenes. Isolating the
  gland in the [second panel](../../assemblies/s1233-abdomen/inspection/r01/abdomen.webp)
  resolves liver occlusion. The panel has independent magnification.
- **Economy.** One fewer refinement on the pancreas, gallbladder and stomach
  reduces the seven exteriors from 209,600 to 114,800 triangles. The pancreas
  falls from 92,800 to 23,200. The intact and opened surface comparisons
  against the denser display reached 0.242 and 0.564 mm respectively at
  sampled corresponding points. These are display differences.
- **Action passed.** Recessing the growing inset kept both vessel ends behind
  the current wall. Minimum sampled end margin exceeded 0.415 scene units,
  along the section normal. Independent checks found no exposed end vertices
  across 3,960 samples and confirmed matching local vessel geometry.

### Follow the cut edge and find the DNA loop · 4 / 3 / 3 / 4

- **Fidelity and form.** The open poles were real breaks. Joining the shell
  ends and rooting all 13 folds fixed them. A single rounded band collapsed
  the two visual layers. The [revised section](../../models/cell_forms/inspection/r01/mitochondrion.webp)
  separates them with two ridges and a darker interval. The fold endpoints
  follow the sampled inner wall within 0.0021 local units in detail and
  0.0145 in context. These are illustrative membranes.
- **Readability and economy.** The right pole remains closed in J10 at
  64–70 s with the loop visible. J03 at 45 s places the marker on the fold.
  The original used 39,240 triangles per copy. The new templates use 32,032
  in detail and 5,952 in repeated context. Keep the detailed mesh on the
  entire approach. Never infer a sealed organelle or measured crista spacing.
- **Action passed.** Check the sampled seam at both poles and both edges,
  orbit and return to the marker. Visibility remains independent across
  copies. The central film retains its own directed membrane section.

### Distinguish the rotor and fixed support · 4 / 3 / 3 / 4

- **Fidelity and form.** The [bovine](../../models/molecular/inspection/r01/6ZPO.webp)
  and [spinach](../../models/molecular/inspection/r01/6FKF.webp) references
  retain 29 and 26 chain traces. A separate [map](../../models/molecular/exports/r01/synthase.json)
  preserves each origin and head, ring, shaft and inhibitor assignment.
  IF1 is visible in the bovine reference and omitted in the active illustration.
- **Readability and economy.** Follow the gold shaft beside the violet support
  at J03 218–294 s. In the plant passage the rear support is partly hidden
  around 450 s and clears in the adjacent orbit. Four-sided traces replace
  six-sided ones. The moving models fall from 123,208 to 82,504 triangles
  and 125,552 to 84,072. The closest ring view shows mild faceting.
- **Action passed.** Check 121 angles per specimen, alternating reference
  and active poses. A marker-only check accepted a stationary ring. The
  replacement checks real ring and shaft vertices, stationary geometry,
  inhibitor state and return. A reference pose supplies no measured motion
  or turnover rate.

## Remaining admissions

| Scope | Decision and evidence | Boundaries |
| --- | --- | --- |
| Three [other cell forms](../../models/cell_forms/asset.record.json) | Preserve both disc profiles, soft packing and the membrane section. The 3,483 flow-disc position values, 521 release poses and 442 muscle poses matched the control. At 393, 399, 408 and 414 s in the beta-cell film the boundaries approach, form a neck, pass cargo and flatten. | Use the sequence to read the opening. Its back wall is ambiguous in a still. At Incretin 232 s the tip is visible before the nearer layer occludes it. No fluid-dynamic or membrane-sealing claim. |
| Four further backbone references and two other coordinate sets | Keep the deposit-specific centers, selections and runs. Split 13 spurious 3J9M links spanning 5.6–24.0 Å in entity 85. All 414 positions remain in 26 runs. Check J10 at 110 s and the distinct neutral DNA and nucleosome views. | Use coordinates to evaluate individual gaps. Do not read them from the silhouette. The reference wheel and the central film's staged assembly are distinct. |
| Twelve metabolic examples, nine further molecular sets | Replay all [preparations](../../models/molecular/asset.record.json). Across 62 rounded surfaces, remove 870 collapsed triangles and split one collinear adjacency. The final 496,294 triangles retain all distinct positions, component counts and signed volumes to numerical precision. No zero-area faces or unmatched edges remain. | 143 merged sites had differing shading bytes, up to 18/255. Preserve small detached components on the ribosome envelope. Limit enlarged globin and precursor surfaces to shape and context. No atomic-contact claims. |

Other uses remain provisional without individual teaching scores. Reopen
for any lost feature, unresolved trace, shifted anchor, or closer teaching
distance. A comparison against a film frame cannot validate its science.

## Verification and recovery

- Rebuilt 29 structural files and verified the authored rotary map from
  35 local deposits. The abdomen replay matched decoded JSON exactly.
  All 35 ports verified. Rechecked the 22 reopened similarity decisions.
  Only reader membership changed. All 144 maintenance relationships passed.
- Checked 98 matched film frames, 11 additional views and 30 targeted
  membrane and receptor views. Used offline Chrome 159, normal-speed
  samples, inspection, reverse seeks and narrow views including 390 × 844.
  The independent still review does not establish continuous playback.
- Four disposable edits reached exactly the reported bundles. Mitochondrion
  reached 23, abdomen 4, rotary map 4 and ribosome 2. All four stale pins
  blocked the build. Rollback reproduced all 32 film files. The bill contact
  check also followed a moving cone scale at 241 poses. Keep that scene local.
- A separate offline npm install and build with no sibling reproduced all
  36 HTML files. Replaying the five preparation readers with their inputs
  recovered 11 local products and three atlas outputs. The extracted
  53-file Life ZIP matched the site and passed the offline player suite.
  The atlas passed 63 illustrated states and seven film returns.
- The prepared set is 7,590,006 bytes. Six paired storage pins reduce
  4,877,334 bytes of JSON to 2,732,315 bytes in med-assets. Retain 38,279,393
  bytes of deposits for replay and 1,896,428 bytes of inspection pairs for
  review. The 32 standalone film files grew from 52,078,420 to 52,089,496
  bytes. The comparison establishes neither a playback speedup nor
  cross-browser parity. No learner study or medical sign-off was conducted.

For reproduction use the [handoff](README.md#refresh-or-roll-back),
[verification gates](../../docs/WORKFLOW.md#verification) and
[Studio checks](https://github.com/qianyizhang/bio-os/blob/9d56f4385e3a3e7ee117e7cf6dd736c7f947a530/docs/shared-models.md).
The control commits preserve prior source and viewing files. Restore the
matched revisions and hydrate Git LFS when replaying a previous decision.
