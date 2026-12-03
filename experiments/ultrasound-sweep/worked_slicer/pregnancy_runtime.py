"""Generate isolated Worked pregnancy renderer modules from the frozen slicer."""

import math

from assetkit.ultrasound.runtime import runtime_file

from .overlay import REPO, replace_once
from .schema import check_pose, finite

SCAN = 'wave5d-pregnancy-scan.js'
BMODE = 'wave5d-pregnancy-bmode.js'
RUNTIME = 'wave5d-slicer-registered.js'
NUCHAL = 'wave5d-first-nuchal.js'


def dot(first, second):
    return sum(a * b for a, b in zip(first, second, strict=True))


def registered_filename(family):
    stage = family.removeprefix('pregnancy-')
    return RUNTIME if stage == 'early' else RUNTIME.replace('wave5d-', f'wave5d-{stage}-', 1)


def check_chapters(config, family):
    requires = config.get('reportRequires')
    report_hold = config.get('reportHold')
    if report_hold is not None and (family != 'pregnancy-late' or not isinstance(report_hold, str)
                                    or not report_hold or not requires):
        raise ValueError('An ordinary impression hold needs a separately gated late impression')
    if family == 'pregnancy-late':
        from .late_runtime import validate

        validate(config)
    reportable = {chapter['id'] for chapter in config['chapters'] if chapter.get('requiredParts') or chapter['marks']}
    if requires and ('reportSummary' in config or not requires['unavailable'] or not requires['chapters']
                     or not set(requires['chapters']) <= reportable):
        raise ValueError('The impression must depend on visible registered evidence')
    for chapter in config['chapters']:
        key = chapter['id']
        shown = chapter.get('displayParts')
        if shown is not None and (
            family != 'pregnancy-mid' or not isinstance(shown, list) or not shown or len(set(shown)) != len(shown)
            or not set(shown) <= {part['id'] for part in config['parts']}
        ):
            raise ValueError(f'3D locator branches need explicit registered parts: {key}')
        probes = chapter.get('probePoses')
        if probes is not None:
            if len(probes) != chapter['frames'] or chapter['acquisition'] != 'runtime-slicer':
                raise ValueError(f'Physical probe poses must cover the runtime timeline: {key}')
            poses = chapter.get('poses', [chapter['pose']] * chapter['frames'])
            for probe, pose in zip(probes, poses, strict=True):
                check_pose(probe if 'lensRadiusMm' in probe else {
                    key: value for key, value in probe.items() if key != 'sectorHalfAngleDeg'
                })
                angle = probe['sectorHalfAngleDeg']
                if probe['probe'] not in ('curved', 'endocavitary') or not finite(angle) or not 0 < angle < 90:
                    raise ValueError(f'Unspecified physical probe aperture: {key}')
                if (any(abs(dot(probe[axis], probe[axis]) - 1) > 1e-6 for axis in ('width', 'beam'))
                        or abs(dot(probe['width'], probe['beam'])) > 1e-6):
                    raise ValueError(f'Physical probe axes must be orthonormal: {key}')
                width, beam = pose['width'], pose['beam']
                normal = [width[i - 2] * beam[i - 1] - width[i - 1] * beam[i - 2] for i in range(3)]
                offsets = [a - b for a, b in zip(probe['contact'], pose['contact'], strict=True)]
                if (abs(dot(normal, offsets) * config['coordinates']['voxelMm']) > 1e-4
                        or abs(dot(normal, probe['width'])) > 1e-6 or abs(dot(normal, probe['beam'])) > 1e-6):
                    raise ValueError(f'Physical probe and displayed crop planes differ: {key}')
        for mark in chapter['marks']:
            if (mark.get('perimeter') or mark.get('gap') or mark.get('scene') or 'clearOf' in mark) and (
                family not in ('pregnancy-mid', 'pregnancy-late') or chapter['acquisition'] != 'runtime-slicer'
                or mark.get('perimeter') and (mark.get('gap') or mark.get('scene'))
                or mark.get('gap') and 'lineMm' not in mark
            ):
                raise ValueError(f'Invalid mid-trimester physical measurement: {key}/{mark["id"]}')
            if 'clearOf' in mark and (
                not isinstance(mark['clearOf'], list) or not mark['clearOf'] or mark['part'] in mark['clearOf']
                or not set(mark['clearOf']) <= set(chapter.get('requiredParts', []))
                or mark.get('gap') or mark.get('perimeter') or 'lineMm' not in mark
            ):
                raise ValueError(f'A fluid chord requires all named interfering anatomy: {key}/{mark["id"]}')
            if mark.get('gap') and (
                not isinstance(mark.get('gapTissues'), list) or not mark['gapTissues']
                or mark['part'] in mark['gapTissues'] or not set(mark['gapTissues']) <= set(chapter['parts'])
            ):
                raise ValueError(f'An opening needs visible registered material between both rims: {key}/{mark["id"]}')
            if 'lineMm' not in mark:
                continue
            line = mark['lineMm']
            if (line.keys() != {'point', 'direction'}
                    or any(len(vector) != 2 or not all(map(finite, vector)) for vector in line.values())
                    or not math.isclose(math.hypot(*line['direction']), 1, abs_tol=1e-6)
                    or any(option in mark for option in ('innerPart', 'sourceX', 'span'))):
                raise ValueError(f'Invalid oriented caliper: {key}/{mark["id"]}')
        dating = chapter.get('dating')
        if dating and (dating['formula'] not in ('early', 'bmus')
                       or dating['mark'] not in {mark['id'] for mark in chapter['marks']}):
            raise ValueError(f'Dating requires a calibrated CRL mark: {key}')
        nuchal = chapter.get('nuchal')
        if nuchal is not None:
            mark = next((mark for mark in chapter['marks'] if mark['id'] == nuchal['mark']), None)
            if (family != 'pregnancy-first' or chapter['acquisition'] != 'runtime-slicer' or mark is None
                    or len({mark['part'], nuchal['skin'], nuchal['amnion']}) != 3
                    or not {mark['part'], nuchal['skin'], nuchal['amnion'], 'fetus'} <= set(chapter.get('requiredParts', []))
                    or not finite(nuchal['minimumGapMm']) or nuchal['minimumGapMm'] <= 0
                    or not finite(nuchal.get('expectedGapMm')) or nuchal['expectedGapMm'] < nuchal['minimumGapMm']
                    or chapter.get('mmode')):
                raise ValueError(f'NT requires separate active fluid, skin and amnion: {key}')
        shadow = chapter.get('acousticWindow')
        if shadow is not None and (
            len(shadow['targetMm']) != 3 or not all(map(finite, shadow['targetMm']))
            or not all(finite(shadow[field]) for field in ('shiftMm', 'halfWidthMm', 'startMm', 'spread'))
            or shadow['halfWidthMm'] <= 0 or shadow['startMm'] >= 0 or shadow['spread'] < 0
            or chapter['acquisition'] != 'runtime-slicer' or chapter['marks']
        ):
            raise ValueError(f'Invalid authored acoustic window: {key}')
        signal = chapter.get('mmode')
        if signal is not None and (
            chapter['acquisition'] != 'runtime-slicer' or signal['part'] not in chapter.get('requiredParts', [])
            or not all(finite(signal[field]) for field in ('lateralMm', 'depthMm', 'amplitudeMm', 'seconds'))
            or type(signal['cycles']) is not int or signal['cycles'] < 1
            or signal['seconds'] <= 0 or signal['amplitudeMm'] <= 0 or signal['depthMm'] <= 0
            or ('motionScaleMm' in signal and (not finite(signal['motionScaleMm']) or signal['motionScaleMm'] <= 0))
            or ('minMotionMm' in signal and (not finite(signal['minMotionMm']) or signal['minMotionMm'] > 0))
            or chapter['evidenceFrame'] != chapter['frames'] - 1
        ):
            raise ValueError(f'Invalid registered M-mode interface: {key}')


def modules(family='pregnancy-early'):
    bmode = runtime_file(REPO, 'mesh-bmode.js').read_text()
    for before, after in (
        ("from './mesh-slicer.js'", "from '../../mesh-slicer.js'"),
        ('// Build one renderer per scan viewport.', (
            f"import {{ moveInterface, pregnancyCaliper }} from './{SCAN}';\n\n"
            '// Build one renderer per scan viewport.'
        )),
        ('overlay = false, sampleBarrier, shadowPart)',
         'overlay = false, sampleBarrier, shadowPart, {within, movement, movingPart} = {})'),
        ('    const materials = [background];', '''    if (movingPart && sections.has(movingPart)) {
      sections.set(movingPart, moveInterface(sections.get(movingPart), movement));
    }
    const materials = [background];'''),
        ('Boolean(sampleBarrier || shadowPart)', 'Boolean(sampleBarrier || shadowPart || within)'),
        ('        const x = cx + wx * lateral + bx * depth;', (
            '        if (within && !within(lateral, depth)) continue;\n'
            '        const x = cx + wx * lateral + bx * depth;'
        )),
        ('mark.id, sectionCaliper(sections.get(mark.part), mark, sections.get(mark.innerPart)),', (
            'mark.id, pregnancyCaliper(sections.get(mark.part), mark, sections.get(mark.innerPart), within ?? (() => true)),'
        )),
        ('return {raster, gray, pixels, sections, status, calipers, visibleParts};', (
            'return {raster, gray, pixels, sections, status, calipers, visibleParts,\n'
            '      partAt: index => materialParts[labels[index]]};'
        )),
    ):
        bmode = replace_once(bmode, before, after)
    bmode = replace_once(bmode, 'scanPixel, sectionCaliper, sliceMeshParts', 'scanPixel, sliceMeshParts')

    runtime = runtime_file(REPO, 'worked_slicer/slicer-registered.js').read_text()
    for before, after in (
        ("from '../../mesh-bmode.js'", f"from './{BMODE}'"),
        ("} from '../../mesh-slicer.js';", (
            "  pointInSource,\n} from '../../mesh-slicer.js';\n"
            f"import {{ datingFromCaliper, fieldFromProbe, isAcquired, mMode, motionAt }} from './{SCAN}';"
        )),
        ('let raster, calipers, status, legends;', 'let raster, calipers, status, legends, signal;'),
        ("status: Object.fromEntries(unavailable.map(id => [id, 'unavailable'])),", (
            "status: Object.fromEntries(unavailable.map(id => [id, 'unavailable'])),\n"
            "        ...(chapter.mmode && {extension: {mode: 'M-mode', status: 'unavailable', reason: 'mesh-missing'}}),"
        )),
        ('      const result = renderMode(plane, sliceParts, marks, overlay, barrier, chapter.shadowPart);', '''      const probe = chapter.probePoses?.[frame];
      const field = fieldFromProbe(plane, probe);
      const window = isAcquired(plane, chapter.acousticWindow, origin);
      const within = (x, y) => field(x, y) && window(x, y);
      const result = renderMode(plane, sliceParts, marks, overlay, barrier, chapter.shadowPart, {
        within, movement: motionAt(chapter, frame), movingPart: chapter.mmode?.part,
      });'''),
        ('      ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);', (
            '      ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);\n'
            '      signal = mMode(ink, chapter, frame, result, within);'
        )),
        ('    calipersAvailable = marks.every(({id}) => calipers.get(id).status === \'measured\');', (
            '    if (chapter.dating && marks.length) value = datingFromCaliper(chapter.dating, calipers);\n'
            '    if (signal) value = signal.readout;\n'
            "    calipersAvailable = (signal?.available ?? true) && marks.every(({id}) => calipers.get(id).status === 'measured');"
        )),
        ('      status: status && Object.fromEntries(status),', (
            '      status: status && Object.fromEntries(status),\n'
            '      ...(signal && {extension: signal.evidence}),'
        )),
        ("      probeTypes: [...new Set(chapters.map(chapter => chapter.pose.lensRadiusMm ? 'curved' : 'linear'))],", (
            '      probeTypes: [...new Set(chapters.flatMap(chapter => chapter.probePoses?.map(probe => probe.probe) ??\n'
            "        [chapter.pose.lensRadiusMm ? 'curved' : 'linear']))],"
        )),
        ('        for (const [id, mesh] of meshes) mesh.visible = selected.has(id);', '''        for (const [id, mesh] of meshes) {
          mesh.visible = selected.has(id);
          const displacement = chapter.mmode?.part === id ? motionAt(chapter, frame) : 0;
          mesh.position.fromArray(origin.map((coordinate, axis) => coordinate + displacement * plane.beam[axis]));
        }
        const probe = chapter.probePoses?.[frame];
        if (probe) {
          const edge = plane.fieldWidthMm / 2, bottom = plane.fieldDepthMm;
          const corners = [[-edge, 0], [edge, 0], [edge, bottom], [-edge, bottom]]
            .map(point => toRas(pointInSource(plane, point)));
          return {contact: toRas(probe.contact), width: probe.width, beam: probe.beam,
            fieldWidth: probe.fieldWidthMm, depth: probe.fieldDepthMm, probe: probe.probe,
            lensRadius: probe.lensRadiusMm, halfAngle: probe.sectorHalfAngleDeg, corners};
        }'''),
        ('        measurements[chapter.id] = calipersAvailable && !chapter.marks.length',
         '        measurements[chapter.id] = calipersAvailable && !chapter.marks.length && !chapter.mmode'),
    ):
        runtime = replace_once(runtime, before, after)
    if family == 'pregnancy-first':
        runtime = replace_once(runtime, f"from './{SCAN}';", (
            f"from './{SCAN}';\nimport {{ nuchalMeasurement }} from './{NUCHAL}';"
        ))
        runtime = replace_once(runtime, 'signal = mMode(ink, chapter, frame, result, within);', (
            'signal = mMode(ink, chapter, frame, result, within) ?? nuchalMeasurement(chapter, marks, result, within, origin);'
        ))
        runtime = replace_once(runtime, 'if (signal) value = signal.readout;',
                               'if (signal?.readout !== undefined) value = signal.readout;')
        runtime = replace_once(runtime, "reason: 'mesh-missing'}}),", (
            "reason: 'mesh-missing'}}),\n"
            "        ...(chapter.nuchal && {extension: {mode: 'NT', status: 'unavailable', reason: 'mesh-missing'}}),"
        ))
    extension = {}
    if family in ('pregnancy-mid', 'pregnancy-late'):
        from . import mid_runtime

        runtime, extension = mid_runtime.modules(runtime, bmode, BMODE, SCAN, family.removeprefix('pregnancy-'))
    if family == 'pregnancy-late':
        from . import late_runtime

        runtime, late = late_runtime.modules(runtime)
        extension.update(late)
    result = {registered_filename(family): runtime.encode(), BMODE: bmode.encode(),
              SCAN: runtime_file(REPO, 'worked_slicer/pregnancy-scan.js').read_bytes()}
    if family == 'pregnancy-first':
        result[NUCHAL] = runtime_file(REPO, 'worked_slicer/pregnancy-nuchal.js').read_bytes()
    return result | extension
