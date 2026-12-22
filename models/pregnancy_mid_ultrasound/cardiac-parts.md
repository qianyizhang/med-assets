# Inspect the registered fetal heart

The local guided case uses `cardiac-parts-r02` for a synthetic 20-week
subject. The earlier `cardiac-parts-r01` remains the matched comparison.
Both are orientation drafts with no clinical or teaching qualification.

## Venous return and valve positions

[Source recipe](recipes/cardiac_return.py) · [Owner record](asset.record.json) ·
[Pulmonary venous anatomy](https://pmc.ncbi.nlm.nih.gov/articles/PMC10435640/) ·
[Screening planes](https://www.isuog.org/static/a529f402-06f9-42b6-ae9abdc736c43bf2/UOG-2023-Carvalho-ISUOG-Practice-Guidelines-updated-fetal-cardiac-screening.pdf#page=3)

Find the superior and inferior pulmonary veins on each side. The four
tapered inlets run from the modeled lung surfaces into the posterior left
atrium. The sleeves occupy cuts in the atrial wall. The right pair passes
behind the right atrium. Intrapulmonary branches are outside this model.

Inspect the muscle projections carved out of each ventricular cavity.
The mitral and tricuspid inserts include simplified cords to the papillary
tips. Each insert is a continuous scalloped surface. The two mitral and
three tricuspid leaflet regions and the three cusps of each outflow
valve share seams within their respective mesh. Inspect an entire valve
at once. The closed and open configurations are distinct authored solids.
Use one configuration per valve. These inserts occupy the corresponding
cavity and annular margin, with leaflet material taking priority during
rasterization. Keep the original atrial flap. Omit the two previous valve
planes and the previous wall and lumen selectors.

| Configuration | Mitral and tricuspid | Aortic and pulmonary |
| --- | --- | --- |
| Workbench ejection study | Closed | Open |
| Companion filling field | Open | Closed |

The chamber walls stay fixed. The valve switch demonstrates two positions.
It supplies no intermediate motion, flow, pressure or fetal timing. Chordal
attachments, valve dimensions, leaflet shapes and muscle relief are schematic.
At 0.2 mm, the finest details can disappear from the acoustic field.
Face contact is a sampled connectivity test only.

The [volume builder](../../experiments/ultrasound-sweep/volumetric/README.md#rebuild-the-articulated-fetal-heart)
checks the pulmonary inlets against both the lungs and left atrium, tests
open and closed contacts at all four valves, and checks that only cells
occupied by a valve in one or both states change when switching phases.

## Earlier chamber and arch assembly

[Recipe](recipes/cardiac_parts.py) · [Export identities](asset.record.json) ·
[Registered assembly](registered-fits.md) ·
[ISUOG cardiac screening, Figures 3–9](https://www.isuog.org/static/a529f402-06f9-42b6-ae9abdc736c43bf2/UOG-2023-Carvalho-ISUOG-Practice-Guidelines-updated-fetal-cardiac-screening.pdf#page=3)

The closest inputs are the wall and shared blood space of
`anatomy:authored:pregnancy-mid@arch-fit-r02`. One solid joins all chambers
and vessels. A rigid pose cannot isolate a ventricle. The older
[standalone landmarks](recipes/cardiac-landmarks-r01/README.md) use a
different acquisition and lack the extended arch junction. The first chamber assembly changes the fitted ventricular apex, RV shoulder, atrial
contours and septal course. A tapered moderator band occupies a matching
cut in the right ventricular cavity. These authored shapes use the prior
valve and outflow positions as constraints. Their exact dimensions and
cut locations are schematic. The archived study keeps its own geometry.

The [cardiac candidate builder](../../experiments/ultrasound-sweep/volumetric/README.md#rebuild-the-articulated-fetal-heart)
rebuilds the registered chest field from the packed parts. It checks direct
voxel contact at both ventricular outlets, the two pulmonary branches,
the caval and atrial junctions, the ductal junction and both ends of
the moderator band. All new labels inherit the corresponding acoustic
material from the original study. The old wall, septum and shared blood
space remain inputs for the separate frozen study.

Keep the maternal right, anterior and superior coordinates in millimetres.
The first recipe works in the fetal frame of the [upper chest fit](registered-fits.md)
with fetal left at negative local X. It uses the gap between ventricular
components, an oblique plane through the atrioventricular openings and a
partition across the modeled atrial communication. Root and branch cuts
separate the two arch limbs, caval segment and paired pulmonary branches.
The aortic part includes the common distal junction. The ductal part ends
at an inferred transverse cut before that junction. The great-vessel wall
includes the descending segment. Reuse the existing valve planes, flap and
airway unchanged. Replace the prior blood space, wall and septum together.
Omit the overlapping material selectors when displaying this assembly.

All cut faces close the parts for independent inspection. Their seams are
inferred viewing boundaries. They do not depict valves, vessel occlusion,
measured diameters, flow, oxygenation or evidence of patency. The schematic
surface and static valve landmarks do not support diagnosis or timing.

## Replay both revisions

Use the project environment on Python 3.12 with NumPy 2.5.5, the cached Manifold wheel and hydrated Git LFS files.

```sh
STUDY=$(mktemp -d "$PWD/.artifacts/fetal-parts.XXXXXXXX")
uv pip install --offline --no-deps --only-binary :all: \
  --target "$STUDY/lib" manifold3d==3.3.2
PYTHONPATH="$STUDY/lib" .venv/bin/python -B models/pregnancy_mid_ultrasound/recipes/cardiac_parts.py
PYTHONPATH="$STUDY/lib" .venv/bin/python -B models/pregnancy_mid_ultrasound/recipes/cardiac_return.py
```

The default check compares every packed file byte for byte. Pass
`--output FRESH_DIRECTORY` to inspect a clean build. Each reimport must
satisfy the closed slicer topology check and expected component counts.
In the first revision, interior markers check each named blood space. For each sculpted parent, the
reassembled symmetric difference and summed excess volume must each be
at most 0.01 mm³ after float32 storage. These numerical checks protect
the partition after sculpting. Keep the parent pins for the scanner, replay
and rollback. Reassess the parts if the study changes.
