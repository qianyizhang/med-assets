# Coupled fetal fits for local comparison

Use the [trunk and thigh](trunk-fit.md) as the starting assembly,
including the corrected fetal envelope and valve planes. The [34 pinned
inputs](recipes/registered-fits/inputs.json) include the established skeletal,
cord and limb context. All outputs are packed in the same maternal RAS
millimetres. The recipe works around (−31, 35, 94) mm with the fetal axes
of the trunk. It converts the older scene-unit inputs exactly once.

These project-authored drafts support an engineering comparison on one
synthetic 20-week case. The [selected Guides study](../../reviews/ultrasound/README.md#trace-guides-inputs)
includes some of these exact surfaces. They remain outside the teaching register
and carry no independent teaching qualification.
The existing Worked visits, measurement surfaces and reference anatomy
remain available. AssetKit reuse found different geometry against the
listed parents. Repositioning the old parts cannot change an internal
junction or resolve multiple tissue collisions with fixed endpoints.

## Upper chest

The [arch fit](arch-fit-r01.json) replaces the upper portions of the two
arches and superior vena cava. Variable-radius sweeps meet the original
ports between fetal z = 60.05 and 60.97 mm. The heart wall shares its inner
boundary with the new blood space. Keep the three branch selectors hidden.
They assign material inside the common channels. Do not render their
overlaps a second time.

The [arch recipe](recipes/registered-fits/arch_fit.py) moves the tracheal
wall and fluid together. The [adjacent tissue](recipes/registered-fits/thoracic_context.py)
extends the lung apices and fits a thymic surface anteriorly. See
[ISUOG cardiac screening, figure 9](https://www.isuog.org/static/a529f402-06f9-42b6-ae9abdc736c43bf2/UOG-2023-Carvalho-ISUOG-Practice-Guidelines-updated-fetal-cardiac-screening.pdf#page=9)
for the relative arrangement and acquisition sequence. At z = 64.25 mm
the model's transverse tracheal spans are about 4.0 mm outside and 2.2 mm
inside. The [anatomical series](https://pubmed.ncbi.nlm.nih.gov/22648261/)
measured external diameter and internal area at different levels in
dissected specimens. It informs scale only. This case cannot establish
caliber, flow, patency, arch sidedness in patients or diagnostic performance.

### Extended junction

Use the [extended fit](arch-fit-r02.json) for the later comparison.
It supersedes four entries in the first draft for this study only.
The two selectors, shared blood space and corresponding wall are generated
together from the same locked roots. The original tracheal pair, superior
vena cava, lungs and thymus from the first fit stay fixed. The changed
course carries the posterior limb beyond the confluence. It does not
add a second connection or extend the teaching claim. Keep the shorter
shape as a matched control. The short distal course made the common
descending segment hard to follow. Both fits remain engineering comparisons.

[PR #352](https://github.com/qianyizhang/med-assets/pull/352) separated
the four short controls from the extended reader. Replay reproduced all four
originals byte for byte (2,367,752 bytes), so the current package keeps only
the five shared surfaces from `arch-fit-r01`. The original [assignment](arch-fit-r01.json)
still records all nine hashes. Its four superseded export IDs identify the
[historical comparison](https://github.com/qianyizhang/med-assets/tree/fa07ad78f5f572aad01d5f9379ae8dbac4b2b67c/models/pregnancy_mid_ultrasound/exports/arch-fit-r01).
A fresh Git LFS fetch at that revision matched all four original digests.

## Pelvis and thigh

The [pelvic fit](pelvis-fit-r01.json) retains the original
`fetal-tail-r01` bladder. [Paired iliac blades and arterial paths](recipes/registered-fits/pelvic_fit.py)
are fitted around that bladder and the lower spinal centers. Both tips
end inside the native cord envelope. The [muscle clearance](../pregnancy_mid_biometry_worked/thigh-fit-r02.json)
is part of the same build. It preserves the two cartilage caps and the
shaft as separate, byte-identical inputs. Keep the real proximal cartilage
on cuts that intersect it.

| Solid pair | Original overlap | Fitted overlap |
| --- | ---: | ---: |
| Muscle and arterial channels | 60.73 mm³ | 0 |
| Muscle and bladder | 5.55 mm³ | 0 |
| Arteries and umbilical vein | 6.97 mm³ | 0 |
| Arteries inside the cord envelope | 15.15 mm³ | 4.01 mm³ |

The last contact is intentional. Neither terminal is a full cord tracing.
Use the [20 + 2 planes method, plane 14](https://obgyn.onlinelibrary.wiley.com/doi/10.1002/uog.29299)
and the [second-trimester pictorial guide](https://pmc.ncbi.nlm.nih.gov/articles/PMC5029995/)
for the intended relationship and role of color imaging. The
[iliac series](https://pubmed.ncbi.nlm.nih.gov/11529996/) informs the
skeletal context only. The static grayscale profiles cannot establish
arterial identity, flow, number, angles or obstruction.

## Replay the surfaces

Use Python 3.12 from the repository root with the project installed, hydrated Git LFS and the prepared scientific cache. The two builds each require a new directory below `.artifacts`. The registered recipes import the [packed mesh reader and writer](../../experiments/ultrasound-sweep/volumetric/bake_regional_volumes.py) and the [assembly checks](check_trunk_fit.py).

```sh
mkdir -p .artifacts
STUDY=$(mktemp -d "$PWD/.artifacts/fetal-assembly.XXXXXXXX")
G=models/pregnancy_mid_ultrasound/recipes/registered-fits
export UV_CACHE_DIR="${US_SCIENTIFIC_CACHE:-$HOME/.cache/uv}"
uv pip install --offline --no-deps --only-binary :all: \
  --target "$STUDY/lib" manifold3d==3.3.2
export PYTHONPATH="$STUDY/lib:$PWD/models/pregnancy_mid_ultrasound:$PWD/experiments/ultrasound-sweep/volumetric"
export OMP_NUM_THREADS=1
run_surface_check() {
  uv run --offline --no-sync --with numpy==2.5.5 --with scipy==1.18.1 \
    --with scikit-image==0.26.0 --with trimesh==5.2.0 --with pymeshlab==2025.7.post1 \
    --with pillow==13.0.0 --with nibabel==5.4.2 python -B "$@"
}
run_surface_check "$G/build.py" "$STUDY/short"
run_surface_check "$G/check.py" "$STUDY/short"
run_surface_check "$G/extend.py" "$STUDY/extended"
run_surface_check "$G/check.py" "$STUDY/extended" --extended
```

The [checker](recipes/registered-fits/check.py) requires all 12 regenerated
files in each fit to match their assignments. The short check verifies the
four rebuilt controls against the original SHA-256 and byte counts. It reads
the other eight surfaces from their owners. The extended check uses all 12
current exports. Both checks inspect the triangles,
including pairs sharing one vertex. It checks the retained basal faces,
topology, selector contacts and the solids against the body, cavity and
other inputs. Allow the original valve and flap interfaces inside the
blood and the original pulmonary branch selector contacts. Require their
volumes to remain fixed within 0.000001 mm³. The latter includes a small
pre-existing contact with the wall of about 0.00088 mm³. This checks a
specific static assembly. It cannot establish motion, grayscale visibility
or measurement safety.
