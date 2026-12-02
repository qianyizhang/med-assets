"""Add mid-trimester measurements without replacing an accepted earlier route."""

from assetkit.ultrasound.runtime import runtime_file

from .overlay import REPO, replace_once

BIOMETRY = 'wave5d-mid-biometry.js'


def modules(runtime, bmode, base_bmode, scan, stage='mid'):
    stage_bmode = f'wave5d-{stage}-bmode.js'
    for before, after in (
        (f"from './{scan}';", f"from './{scan}';\nimport {{ measureBiometry }} from './{BIOMETRY}';"),
        ('    const calipers = new Map(marks.map(mark => [', (
            '    const partAt = index => materialParts[labels[index]];\n'
            '    const acquired = within ?? (() => true);\n'
            '    const calipers = new Map(marks.map(mark => ['
        )),
        ('mark.id, pregnancyCaliper(sections.get(mark.part), mark, sections.get(mark.innerPart), within ?? (() => true)),', (
            'mark.id, mark.gap || mark.perimeter || mark.clearOf\n'
            '        ? measureBiometry(sections.get(mark.part), mark, raster, acquired, partAt, sections)\n'
            '        : pregnancyCaliper(sections.get(mark.part), mark, sections.get(mark.innerPart), acquired),'
        )),
        ('partAt: index => materialParts[labels[index]]', 'partAt'),
    ):
        bmode = replace_once(bmode, before, after)

    for before, after in (
        (f"from './{base_bmode}';", (
            f"from './{stage_bmode}';\nimport {{ drawCircumferences }} from './{BIOMETRY}';"
        )),
        ('result.lengthMm.toFixed(1)', '(result.perimeterMm ?? result.lengthMm).toFixed(1)'),
        ('  let value, calipersAvailable;', '  let value, calipersAvailable, sceneMeasurement;'),
        ('  function drawScan(ctx, chapter, frame, overlay) {', (
            "  function drawScan(ctx, chapter, frame, overlay) {\n"
            "    const visibleViewport = ctx.canvas.id === 'scan';\n"
            '    if (visibleViewport) sceneMeasurement = null;'
        )),
        ('    drawSectionCalipers(ink, raster, calipers);', '''    const shortMarks = new Map([...calipers].filter(([, measured]) => !measured.contourMm));
    drawSectionCalipers(ink, raster, shortMarks);
    drawCircumferences(ink, raster, calipers);
    const sceneCalipers = Object.fromEntries(marks.filter(mark => mark.scene && calipers.get(mark.id).status === 'measured')
      .map(mark => [mark.id, calipers.get(mark.id).endpointsMm.map(endpoint => toRas(pointInSource(plane, endpoint)))]));
    if (visibleViewport && Object.keys(sceneCalipers).length) {
      sceneMeasurement = {chapter: chapter.id, frame, endpoints: Object.values(sceneCalipers)[0]};
    }'''),
        ('      ...(signal && {extension: signal.evidence}),', (
            '      ...(signal && {extension: signal.evidence}),\n'
            '      ...(Object.keys(sceneCalipers).length && {sceneCalipers}),'
        )),
        ('    const meshes = new Map();', '''    const meshes = new Map();
    const marker = new THREE.Group();
    const markerMaterial = new THREE.MeshBasicMaterial({color: '#f7cf81', depthTest: false});
    const ruledLine = new THREE.Line(new THREE.BufferGeometry().setAttribute('position',
      new THREE.Float32BufferAttribute(new Float32Array(6), 3)),
      new THREE.LineBasicMaterial({color: '#f7cf81', depthTest: false}));
    const tips = [0, 1].map(() => new THREE.Mesh(new THREE.SphereGeometry(1.15, 10, 6), markerMaterial));
    marker.add(ruledLine, ...tips);
    marker.traverse(node => { node.renderOrder = 15; });
    ruledLine.frustumCulled = false;
    marker.visible = false;
    anatomy.add(marker);'''),
        ('        const selected = new Set(active.get(chapter.id).map(part => part.id));', (
            '        const selected = new Set(chapter.displayParts ?? active.get(chapter.id).map(part => part.id));'
        )),
        ('        return active.get(chapter.id).filter(p => !isSkin(p) && !missing.has(p.id));', (
            '        const shown = chapter.displayParts ? parts.filter(part => chapter.displayParts.includes(part.id))\n'
            '          : active.get(chapter.id);\n'
            '        return shown.filter(p => !isSkin(p) && !missing.has(p.id));'
        )),
        ('        const probe = chapter.probePoses?.[frame];', '''        marker.visible = sceneMeasurement?.chapter === chapter.id && sceneMeasurement.frame === frame;
        if (marker.visible) {
          const {endpoints} = sceneMeasurement;
          const positions = ruledLine.geometry.getAttribute('position');
          for (let i = 0; i < tips.length; i++) {
            tips[i].position.fromArray(endpoints[i]);
            positions.setXYZ(i, ...endpoints[i]);
          }
          positions.needsUpdate = true;
        }
        const probe = chapter.probePoses?.[frame];'''),
        ('      dispose() {\n        anatomy.traverse', (
            '      dispose() {\n'
            '        markerMaterial.dispose();\n'
            '        ruledLine.material.dispose();\n'
            '        anatomy.traverse'
        )),
    ):
        runtime = replace_once(runtime, before, after)
    return runtime, {stage_bmode: bmode.encode(),
                     BIOMETRY: runtime_file(REPO, 'worked_slicer/pregnancy-biometry.js').read_bytes()}
