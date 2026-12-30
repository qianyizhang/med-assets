# Abdominal orientation for metabolic films

Locate the pancreas behind the stomach and relate the portal region to the
liver. This is a display assembly of seven TotalSegmentator v2.0.1 s1233
exteriors. The [same-case Workshop study](../workshop-s1233/README.md)
addresses a wider digestive route. These seven parts use the registered r02
[pancreas](../../models/pancreas_s1233/README.md),
[liver](../../models/liver_s1233/README.md) and
[portal and splenic vein](../../models/portal_vein_s1233/README.md) plus
Workshop stomach, gallbladder, spleen and aorta. The film supplies the
separate bowel fit, vessels, duct, islet recess and motion. Keep all seven
in one frame. No lumen continuity, intrinsic islet position, section tracing
or clinical measurement is supported.

## Replay

From the repository root with hydrated inputs and the project environment,
run `uv run python assemblies/s1233-abdomen/rebuild.py --output /tmp/abdomen-replay.json`
with a fresh filename. Compare with [r01](exports/r01/abdomen.json.gz) using
`gzip -dc assemblies/s1233-abdomen/exports/r01/abdomen.json.gz | cmp - /tmp/abdomen-replay.json`. The [record](asset.record.json) pins every donor. The three packed
voxel meshes share the Workshop affine. After conversion to RAS millimetres,
subtract (0, 175, 335) and map to (−x, z, y). This right-handed frame points
left, superior and anterior. Each JSON key identifies a part. The part ID `portal-vein` maps to `portal_vein`. Other IDs match their keys. Its two base64
arrays are little-endian signed int16 XYZ triples in hundredths of a mm and
unsigned uint16 triangle indices. Quantization describes storage precision.

[Orientation review and limits](../../lessons/bio-os/README.md) ·
[Pancreas source exception](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md)

Jakob Wasserthal and contributors, University Hospital Basel,
[TotalSegmentator v2.0.1](https://zenodo.org/records/10047263), CC BY 4.0.
The surfaces are selected, simplified, fitted and repacked. Keep the
[Workshop notices](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).
The [recipe license](LICENSE) covers code adapted from Bio OS.
