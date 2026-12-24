# Worked 20-week abdominal wall and cord

Use the separate wall rim, sac membrane, bowel and cord in the two saved omphalocele acquisitions. The ventral rim leaves the neck open. The bowel passes through that opening inside a continuous membrane, and the altered cord attaches near the apex and joins the native distal course. The thin aperture label is a translucent B-mode teaching surface with zero locator opacity. The 3D rim has no cap across the opening.

All exports share the native 20-week maternal frame with positive right, anterior and superior axes and 1.5 mm scene units. [Input pins](inputs.json) identify the authored fields, the exact worked case recipes and the stage cord and fetal mesh lineage. The [owner record](asset.record.json) binds every new export.

The normal and limited cord acquisitions use a denser replay of the authored cord trajectory. The existing r05 display mesh has a documented 1.179 mm local simplification difference near the disc and remains the original static companion. The altered cord uses the same denser distal trajectory and preserves the worked apical attachment.

## Replay

Run from the repository root with the study’s Python 3.12 dependencies and PyMeshLab 2025.7.post1.

```sh
python models/pregnancy_mid_wall_worked/rebuild.py "$FRESH_EXPORTS"
```

Compare the generated identities with the [owner record](asset.record.json). The [worked slice replay](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-wall/README.md) checks the saved contours, individual caliper tips, tissue anchors and model relationships. These exports model teaching anatomy in the named acquisitions.

## Wave 2 placement audit

Keep `r01:native-cord` and `r01:altered-cord` at their 9,000-triangle Worked resolution. The 6,952-triangle governed display comparison has different sampling, and the altered variant also changes the apical attachment. The same revision keeps the open fetus, neck, rim, bowel, membrane and fluid. These fields preserve the defect and have no full correspondence to the intact stage anatomy.
