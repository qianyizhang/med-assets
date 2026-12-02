"""Build the opt-in Worked carotid signal and report modules from pinned readers."""

from assetkit.ultrasound.runtime import runtime_file

from .overlay import REPO, replace_once

RATIOS = 'wave5c-carotid-ratios.js'
REPORT = 'wave5c-carotid-report.js'
DOPPLER = 'wave5c-worked-doppler.js'
CORE = 'wave5c-duplex.js'
RUNTIME = 'wave5c-slicer-carotid.js'


def ratio_plan(record):
    return {
        side: {
            'cca': f'{side}-distal-cca',
            'ica': ['right-before', 'right-jet', 'right-beyond', 'right-distal-ica']
            if record['id'] == 'carotid-plaque' and side == 'right'
            else [f'{side}-proximal-ica', f'{side}-distal-ica'],
        }
        for side in ('right', 'left')
    }


def configure_report(record):
    config = record['workedSlicer']
    config['dopplerRatios'] = ratio_plan(record)
    ratios = ('right', 'left') if record['id'] == 'carotid-normal' else ('right',)
    config['reportRatios'] = ratios
    requires = {
        chapter['id'] for chapter in config['chapters']
        if (chapter['marks'] or chapter.get('requiredParts'))
        and not chapter.get('doppler', {}).get('expectedUnavailable')
    }
    for side in ratios:
        plan = config['dopplerRatios'][side]
        requires.update([plan['cca'], *plan['ica']])
    config['reportSummary'] = {
        'requires': sorted(requires),
        'unavailable': 'Impression unavailable until its registered anatomy and measurements load.',
    }


def doppler_runtime(source):
    start = source.index('function gateVisible(')
    stop = source.index('\nfunction availableGate(', start)
    visibility = '''function gateVisible({raster, gray}, gate, length) {
  const [x, top] = scanPixel(raster, [gate.lateral, gate.depth - length / 2]);
  const [, bottom] = scanPixel(raster, [gate.lateral, gate.depth + length / 2]);
  const first = Math.round(top), last = Math.round(bottom), col = Math.round(x);
  const boundary = Math.abs(x - (col - .5)) <= 1e-9;
  if (col >= raster.columns || col < (boundary ? 1 : 0) || first < 0 || last >= raster.rows) return false;
  for (let row = first; row <= last; row += 1) {
    const pixel = row * raster.columns + col;
    if (!gray[pixel] || (boundary && !gray[pixel - 1])) return false;
  }
  return true;
}
'''
    source = source[:start] + visibility + source[stop:]
    source = replace_once(source, 'const key = JSON.stringify([plane.contact, plane.beam, plane.width]);', '''
    const sections = [chapter.doppler.lumen, chapter.doppler.plaque].map(id => result.sections.get(id));
    const key = JSON.stringify([plane.contact, plane.beam, plane.width, plane.mmPerUnit,
      plane.fieldWidthMm, plane.fieldDepthMm, ...sections.map(section => [section?.status, section?.loops])]);'''.lstrip())
    return replace_once(source, '  const spectral = duplexSample(chapter.doppler.station, scope.acquisition);', '''
  const {station, colorOnly} = chapter.doppler;
  if (colorOnly) {
    const {beamDirection, flowDirection} = scope.acquisition;
    const axial = dot(beamDirection, flowDirection);
    const peak = (station.waveform ?? []).reduce((best, sample) =>
      Math.abs(sample[1]) > Math.abs(best[1]) ? sample : best, [0, 0]);
    const projected = colorVelocityAt(station, scope.acquisition, {phase: peak[0], radiusFraction: 0});
    if (projected === null || Math.abs(projected) < .5) return {reason: 'Color projection unavailable', gate: scope.gate};
    return {...scope, spectral: {status: 'measured', measurements: null,
      actualAngleDeg: Math.acos(Math.min(1, Math.abs(axial))) * 180 / Math.PI,
      beamDirection: projected > 0 ? 'toward' : 'away'}};
  }
  const spectral = duplexSample(station, scope.acquisition);'''.lstrip('\n'))


def ratio_runtime(source):
    source = f"import {{carotidRatios}} from './{RATIOS}';\n" + source
    edits = (
        ('const measurements = {}, unavailable = [];', 'const measurements = {}, unavailable = [], signals = {};'),
        ('        drawScan(target, chapter, chapter.evidenceFrame, false);', '''
        drawScan(target, chapter, chapter.evidenceFrame, false);
        if (chapter.doppler && target.canvas.dataset.evidence) {
          const current = JSON.parse(target.canvas.dataset.evidence).doppler;
          const {side, segment} = chapter.doppler.station;
          signals[chapter.id] = {visit: record.id, side, segment,
            status: current?.status, measurements: current?.measurements};
        }'''.lstrip('\n')),
        ('return {measurements, unavailable};',
         'return {measurements, unavailable, ratios: carotidRatios(record.id, config.dopplerRatios, signals)};'),
    )
    for before, after in edits:
        source = replace_once(source, before, after)
    return source


def report_bytes():
    original = runtime_file(REPO, 'worked_slicer/worked-slicer-report.js').read_text()
    original = replace_once(original, "  const summary = document.querySelector('[data-impression-chapters]');", '''
  for (const output of document.querySelectorAll('[data-carotid-ratio]')) {
    const ratio = data.ratios?.[output.dataset.carotidRatio];
    output.value = Number.isFinite(ratio?.value) ? ratio.value.toFixed(2) : 'Withheld';
    if (ratio) output.dataset.strongestIca = ratio.strongestIca;
    else delete output.dataset.strongestIca;
  }
  const summary = document.querySelector('[data-impression-chapters]');'''.lstrip('\n'))
    return replace_once(original, "    const blocked = summary.dataset.impressionChapters.split(' ').some(key =>", '''
    const ratioUnavailable = summary.dataset.requiredCarotidRatios.split(' ').some(side =>
      !Number.isFinite(data.ratios?.[side]?.value));
    const blocked = ratioUnavailable || summary.dataset.impressionChapters.split(' ').some(key =>'''.lstrip('\n')).encode()


def report_page(body, sides):
    label = ('<p>Right ICA/CCA PSV ratio <output data-carotid-ratio="right">Withheld</output></p>'
             '<p>Left ICA/CCA PSV ratio <output data-carotid-ratio="left">Withheld</output></p>')
    body = replace_once(body, b'../worked-slicer-report.js', f'../{REPORT}'.encode())
    attributes = f'<p hidden data-required-carotid-ratios="{" ".join(sides)}" data-impression-chapters='
    body = replace_once(body, b'<p data-impression-chapters=', attributes.encode())
    body = replace_once(body, b'data-impression-unavailable hidden>', b'data-impression-unavailable>')
    return replace_once(body, b'<h3>Limits</h3>', label.encode() + b'<h3>Limits</h3>')
