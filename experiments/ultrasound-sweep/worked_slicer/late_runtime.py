"""Bind late growth and arterial traces to the registered acquisitions."""

from math import dist

from assetkit.ultrasound.runtime import runtime_file

from .overlay import REPO, replace_once
from .schema import finite

UA = 'wave5d-late-ua.js'
GROWTH = 'wave5d-late-growth.js'


def validate(config):
    chapters = {chapter['id']: chapter for chapter in config['chapters']}
    growth = config.get('growth')
    if growth:
        if (growth['chapter'] not in chapters or not finite(growth['priorGrams']) or growth['priorGrams'] <= 0):
            raise ValueError('An interval comparison needs an exact selected chapter and prior point')
        for name in ('hc', 'ac', 'fl'):
            reference = growth[name]
            if reference:
                chapter, mark = reference
                if chapter == growth['chapter'] or chapter not in chapters or not any(
                    row['id'] == mark for row in chapters[chapter]['marks']
                ):
                    raise ValueError(f'Interval growth input has no saved registered mark: {name}')
    sites = {}
    for chapter in chapters.values():
        ua = chapter.get('ua')
        if ua is None:
            continue
        if (chapter['acquisition'] != 'runtime-slicer' or chapter['evidenceFrame'] != chapter['frames'] - 1
                or ua['artery'] not in chapter.get('requiredParts', []) or ua['site'] not in ('node-6', 'node-8')
                or ua['site'] in sites or type(ua['interrupted']) is not bool
                or not isinstance(ua.get('excludes'), list) or len(set(ua['excludes'])) < 2
                or ua['artery'] in ua['excludes'] or not set(ua['excludes']) <= set(chapter.get('requiredParts', []))
                or len(ua['centerlineVoxel']) != 2 or any(len(point) != 3 or not all(map(finite, point))
                                                          for point in [ua['gateVoxel'], *ua['centerlineVoxel']])
                or any(not finite(ua[field]) or ua[field] <= 0 for field in (
                    'lengthMm', 'frequencyMHz', 'prfHz', 'seconds', 'psv', 'cycles',
                )) or type(ua['cycles']) is not int or not finite(ua['edv']) or not 0 <= ua['edv'] <= ua['psv']):
            raise ValueError(f'Late UA requires a distinct registered arterial gate and acquisition: {chapter["id"]}')
        for prior in sites.values():
            separation = config['coordinates']['voxelMm'] * dist(prior['gateVoxel'], ua['gateVoxel'])
            if separation <= (prior['lengthMm'] + ua['lengthMm']) / 2 + .5:
                raise ValueError('Repeated UA requires two disjoint physical gates')
        sites[ua['site']] = ua


def modules(runtime):
    for before, after in (
        ("from '../../mesh-slicer.js';", (
            "from '../../mesh-slicer.js';\n"
            f"import {{ umbilicalSignal }} from './{UA}';\n"
            f"import {{ estimateGrowth, showGrowth }} from './{GROWTH}';"
        )),
        ('let value, calipersAvailable, sceneMeasurement;', 'let value, calipersAvailable, sceneMeasurement, growth;'),
        ('signal = mMode(ink, chapter, frame, result, within);', (
            'signal = mMode(ink, chapter, frame, result, within) ?? umbilicalSignal(ink, chapter, frame, plane, result, within);'
        )),
        ("reason: 'mesh-missing'}}),", (
            "reason: 'mesh-missing'}}),\n"
            "        ...(chapter.ua && {extension: {mode: 'UA PW', status: 'unavailable', reason: 'mesh-missing'}}),"
        )),
        ('    if (signal) value = signal.readout;', (
            '    if (growth && chapter.id === config.growth.chapter) signal = showGrowth(ink, raster, growth);\n'
            '    if (signal) value = signal.readout;'
        )),
        ('  function createModel() {', '''  if (config.growth) {
    const current = document.createElement('canvas').getContext('2d');
    growth = estimateGrowth(config.growth, entry => {
      if (!entry) return null;
      const [id, mark] = entry;
      const chapter = chapters.find(value => value.id === id);
      drawScan(current, chapter, chapter.evidenceFrame, false);
      const state = JSON.parse(current.canvas.dataset.evidence ?? '{}').calipers?.[mark];
      return state?.status === 'measured' ? state.perimeterMm ?? state.lengthMm : null;
    });
  }

  function createModel() {'''),
        ('&& !chapter.mmode\n', '&& !chapter.mmode && !chapter.ua && chapter.id !== config.growth?.chapter\n'),
    ):
        runtime = replace_once(runtime, before, after)
    return runtime, {UA: runtime_file(REPO, 'worked_slicer/late-ua.js').read_bytes(),
                     GROWTH: runtime_file(REPO, 'worked_slicer/late-growth.js').read_bytes()}
