# Worked breast fat

The three [governed meshes](asset.record.json) close small seams in the dominant sided breast-fat shells of the HRA teaching model. The right and left survey exports come from the authored r03 view, whose right breast has a supine deformation. The focused left export comes from the atlas-native r04 view. All use the same authored RAS frame at 1.5 mm per scene unit. Only the sided shell is exported. The standalone breast package owns its original displays and receipts.

The [recipe](recipes/worked-fat-r01/rebuild.py) verifies each donor export digest, retains intact donor triangle coordinates and caps small boundary loops. The [repair record](recipes/worked-fat-r01/geometry.json) reports 33–50 removed triangles, 16–41 cap triangles and a maximum cap diameter of 1.67 mm. The closed shell gives the worked renderer a defined fat interior. It supports regional orientation and tissue shading at the tested stations. The HRA model supplies no validation of clinical coverage, lesion detection, tissue classification, duct orientation or compression response.

Replay from the repository root into a fresh directory.

```sh
PYTHONPATH=experiments/ultrasound-sweep uv run \
  --with numpy==2.2.6 --with pillow==11.3.0 --with scipy==1.16.1 \
  python models/breast_worked_fat/recipes/worked-fat-r01/rebuild.py --output /tmp/breast-worked-fat-replay
```

The two left meshes have about 22,000 triangles each and the right survey mesh has about 73,000. For each mesh a topology-preserving trial targeted 10,000 triangles. Each trial exceeded the 0.5 mm maximum error at a saved section, and the renderer rejected both lighter left shells. The loss was greatest in the lower right station. Retain the seam-repaired exports for the named worked views.
