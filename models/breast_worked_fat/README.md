# Worked breast fat

The three [governed meshes](asset.record.json) close small seams in the dominant sided breast-fat shells of the HRA teaching model. The shared [native breast-fat base](../breast_ultrasound/asset.record.json) supplies all three. The survey recipe poses the donor with `breast-supine-r01` before closing the right and left shells. The focused left export uses the stored native placement. Each mesh uses the authored RAS frame at 1.5 mm per scene unit.

The [recipe](recipes/worked-fat-r02/rebuild.py) verifies the donor digest and pose qualification, retains intact donor triangle coordinates and caps small boundary loops. It removes detached cap pairs and two small inward fragments, and repairs a folded seam on the right. Each output has one closed outward component with consistent winding, connected vertex fans and no duplicate unordered faces. The [repair record](recipes/worked-fat-r02/geometry.json) reports the fragment counts, signed mesh volumes and maximum cap diameter of 1.67 mm.

The shells support regional orientation and tissue shading at the tested stations. PyMeshLab flagged 94 triangles for self-intersection on each left shell and 423 on the right, compared with 94, 94 and 415 on the dominant components of the previous meshes. The review located the right-side flags outside all four tested right imaging fields. The signed mesh volumes document orientation and closure; physical volume measurement, clinical coverage, lesion detection, tissue classification, duct orientation and compression response require separate evidence.

Replay from the repository root into a fresh directory.

```sh
PYTHONPATH=experiments/ultrasound-sweep uv run \
  --with numpy==2.2.6 --with pillow==11.3.0 --with scipy==1.16.1 \
  python models/breast_worked_fat/recipes/worked-fat-r02/rebuild.py --output /tmp/breast-worked-fat-replay
```

The two left meshes have about 22,000 triangles each and the right survey mesh has about 76,000. Across the ten saved breast screening and focused-left stations, the largest measured contour departure from the predecessors is 0.466 mm. [Shared fat qualification](../breast_ultrasound/recipes/fat-envelope/shared-inputs.json)

## Retired r03 trial

Keep the three r02 placements. The two r03 trial meshes reproduced all ten saved scans and overlays, but the shared left shell retained surface pits and a hard-to-see deep boundary. Moving and repacking the right shell introduced triangle crossings. Check every proposed placement after float32 packing, including the visible boundary in grayscale. The three historical comparisons are in `reviews/asset-similarity/decisions.json` at `534cfe28`.
