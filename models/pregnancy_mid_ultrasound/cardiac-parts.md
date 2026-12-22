# Inspect the registered fetal heart

The local guided-case prototype uses `cardiac-parts-r01` for the synthetic
20-week case. Find the four chamber cavities, isolate each outflow and follow
the probe plane through the chest. The parts are draft orientation aids.
They have no clinical or teaching qualification.

## Source and assembly

[Recipe](recipes/cardiac_parts.py) · [Export identities](asset.record.json) ·
[Registered assembly](registered-fits.md) ·
[ISUOG cardiac screening, Figures 3–9](https://www.isuog.org/static/a529f402-06f9-42b6-ae9abdc736c43bf2/UOG-2023-Carvalho-ISUOG-Practice-Guidelines-updated-fetal-cardiac-screening.pdf#page=3)

The closest inputs are the wall and shared blood space of
`anatomy:authored:pregnancy-mid@arch-fit-r02`. One solid joins all chambers
and vessels. A rigid pose cannot isolate a ventricle. The older
[standalone landmarks](recipes/cardiac-landmarks-r01/README.md) use a
different acquisition and lack the extended arch junction. The new assembly changes the fitted ventricular apex, RV shoulder, atrial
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
The recipe works in the fetal frame of the [upper chest fit](registered-fits.md)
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

## Replay

Use the project environment on Python 3.12 with NumPy 2.5.5, the cached Manifold wheel and hydrated Git LFS files.

```sh
STUDY=$(mktemp -d "$PWD/.artifacts/fetal-parts.XXXXXXXX")
uv pip install --offline --no-deps --only-binary :all: \
  --target "$STUDY/lib" manifold3d==3.3.2
PYTHONPATH="$STUDY/lib" .venv/bin/python -B models/pregnancy_mid_ultrasound/recipes/cardiac_parts.py
```

The default check compares every packed file byte for byte. Pass
`--output FRESH_DIRECTORY` to inspect a clean build. Each reimport must
satisfy the closed slicer topology check and expected component counts.
Interior markers check each named blood space. For each sculpted parent, the
reassembled symmetric difference and summed excess volume must each be
at most 0.01 mm³ after float32 storage. These numerical checks protect
the partition after sculpting. Keep the parent pins for the scanner, replay
and rollback. Reassess the parts if the study changes.
