"""Replay the mid-trimester worked biometry and head/limb visit fragments."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import subprocess
import sys
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
from pathlib import Path

import numpy as np
import gestational_anatomy as authored
from med_assets.artifacts import verify_bytes
from scipy.special import ellipe
from verify_mesh_slicer import contour_error, endpoint_error

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
STUDY = REPO / 'experiments/ultrasound-sweep'
WORKED = STUDY / 'worked_slicer'
sys.path.insert(0, str(REPO / 'models/pregnancy_mid_biometry_worked'))
fit = import_module('rebuild')
prior = import_module('worked_slicer.visits.wave-5d.pregnancy-early-normal.reference')
NATIVE = 'pregnancy_mid_ultrasound'
VARIANT = 'pregnancy_mid_biometry_worked'
LIMIT = .5
PORTS = {
    'fetus': ('r01', 'gland', '#edbf91', .56), 'calvarium': ('r01', 'wall', '#ffedbf', .8),
    'spine': ('r01', 'wall', '#ffedbf', .85),
    'ventricles': ('neuro-face-r01', 'fluid', '#66bad5', .83), 'choroid': ('neuro-face-r01', 'wall', '#e1a95a', .88),
    'falx': ('neuro-face-r01', 'wall', '#e8d998', .88), 'cerebellum': ('neuro-face-r01', 'gland', '#ac8ecb', .85),
    'cisterna-magna': ('neuro-face-r01', 'fluid', '#69afdd', .83), 'orbits': ('neuro-face-r01', 'fluid', '#9ecbed', .85),
    'nares': ('neuro-face-r01', 'fluid', '#70b3da', .82), 'upper-lip': ('neuro-face-r01', 'wall', '#f0968a', .9),
    'nasal-bone': ('neuro-face-r01', 'wall', '#ffeac0', .96),
}
SHAPE_PORTS = {
    'head': ('wall', '#ffedbf', .60), 'femur': ('wall', '#ffedbf', .83),
    'cavum': ('fluid', '#82c4ea', .78), 'falx': ('wall', '#e8d998', .88), 'thalami': ('gland', '#b18acb', .77),
    'abdomen': ('gland', '#edbf91', .56), 'stomach': ('fluid', '#66bad5', .83),
    'umbilical-vein': ('lumen', '#80b6d2', .81),
}
CHAPTERS = {
    'biometry-head': ('@head', '@cavum', '@falx', '@thalami'),
    'biometry-abdomen': ('@abdomen', '@stomach', '@umbilical-vein'),
    'biometry-femur': ('fetus', '@femur'),
    'transventricular': ('fetus', 'calvarium', 'ventricles', 'falx', 'choroid'),
    'posterior-fossa': ('fetus', 'calvarium', 'cerebellum', 'cisterna-magna'),
    'orbits': ('fetus', 'orbits'),
    'upper-lip': ('fetus', 'nares', 'upper-lip'),
    'profile': ('fetus', 'upper-lip', 'nasal-bone'),
    'long-spine': ('fetus', 'spine'),
    'axial-spine': ('fetus', 'spine'),
    'limb-0': ('fetus', 'right-forearm'), 'right-hand': ('fetus', 'right-hand'),
    'limb-1': ('fetus', 'left-forearm'), 'left-hand': ('fetus', 'left-hand'),
    'limb-2': ('fetus', 'right-lower-leg'), 'right-foot': ('fetus', 'right-foot'),
    'limb-3': ('fetus', 'left-lower-leg'), 'left-foot': ('fetus', 'left-foot'),
}


def claim(blob):
    return {'bytes': len(blob), 'sha256': sha256(blob).hexdigest()}


def local_field(field):
    def sample(xyz):
        world = np.stack(np.broadcast_arrays(*xyz), axis=-1)
        local = fit.local(world)
        return field(np.moveaxis(local, -1, 0))
    return sample


def load_port(key, kind):
    if key.startswith('@'):
        name = key.removeprefix('@')
        port, owner, rev = f'{kind}-{name}', VARIANT, 'r01'
        tissue, color, opacity = SHAPE_PORTS[name]
    elif key in PORTS:
        port, owner = key, NATIVE
        rev, tissue, color, opacity = PORTS[key]
    else:
        port, owner, rev = key, VARIANT, 'r01'
        tissue, color, opacity = ('wall', '#ffedbf', .84)
    model_path = REPO / 'models' / owner / 'asset.record.json'
    record = load_recipe_asset(model_path)
    revision, = [row for row in record['revisions'] if row['revisionId'] == rev]
    export, = [row for row in revision['exports'] if row['id'] == port]
    path = REPO / export['path']
    raw = verify_bytes(path.read_bytes(), export)
    label = {'@head': 'Calibrated calvarial boundary', '@abdomen': 'Calibrated abdominal skin',
             '@femur': 'Measured ossified femoral shaft', 'cavum': 'Cavum septi pellucidi',
             '@cavum': 'Cavum septi pellucidi', 'orbits': 'Paired orbits'}.get(key, key.removeprefix('@').replace('-', ' ').capitalize())
    ref = {'asset': record['assetId'], 'revision': rev, 'export': port, 'record': model_path.relative_to(REPO).as_posix()}
    return ({'id': 'bio-' + key.removeprefix('@') if not key.startswith('@') else 'bio-' + port,
             'label': label, 'ref': ref, 'file': 'bio-' + port + '.mesh', **claim(raw), 'displayOnly': False,
             'tissue': tissue, 'color': color, 'opacity': opacity,
             'tint': [int(color[i:i+2], 16) for i in (1, 3, 5)]}, path)


def fields(kind):
    hr, ar, fl = fit.shape(kind)
    base = {key: authored.TEMPLATE_FIELDS[key.replace('-', '_')][0] for key in PORTS if key != 'fetus'}
    base['fetus'] = fit.MID.fetus
    base.update({
        '@head': fit.section_shape(fit.HEAD, hr, 29, 0), '@femur': lambda xyz: fit.femur_field(xyz, fl),
        '@abdomen': fit.section_shape(fit.ABDOMEN, ar, 28, 6),
    })
    for key in fit.HEAD_DONORS:
        base['@'+key] = fit.fit_field(authored.TEMPLATE_FIELDS[key.replace('-', '_')][0], fit.HEAD, hr, fit.HEAD_NATIVE)
    for key in fit.ABDOMEN_DONORS:
        base['@'+key] = fit.fit_field(authored.TEMPLATE_FIELDS[key.replace('-', '_')][0], fit.ABDOMEN, ar, fit.ABDOMEN_NATIVE)
    for key, index in fit.SHAFTS.items():
        def paired(xyz, index=index):
            return np.minimum(fit.bone_field(xyz, index, -1), fit.bone_field(xyz, index, 1))
        base[key] = paired
    for index, key in enumerate(('right-hand', 'left-hand', 'right-foot', 'left-foot')):
        def digits(xyz, index=index):
            return fit.MID.digital_bones(xyz, (index,))
        base[key] = digits
    return {key: local_field(field) for key, field in base.items()}


def measured_spans(track):
    measure = track['chapter'].get('measure')
    if not measure:
        return []
    declarations = measure if isinstance(measure, list) else [measure]
    result = []
    for row in declarations:
        if row['type'] == 'ellipse':
            center = np.asarray(row['centre'])
            a, b = row['radii']
            start, stop = center - [a, 0, 0], center + [a, 0, 0]
            perimeter = float(4 * max(a, b) * ellipe(1 - (min(a, b) / max(a, b)) ** 2))
        else:
            start, stop = row['a'], row['b']
            perimeter = None
        label = row['label'].split()[0]
        result.append((label, fit.world([start, stop]), perimeter))
    return result


def extend_perimeter_depth(track, chapter):
    source = track['chapter']
    key = source['id']
    if key != 'biometry-head' and (key != 'biometry-abdomen' or source['kind'] != 'limited'):
        return
    ellipse = source['measure'][0] if key == 'biometry-head' else source['measure']
    acquired = 2 * (ellipse['radii'][1] + 1)
    pose = chapter['pose']
    depth_delta = (acquired - pose['fieldDepthMm']) / 2
    table = chapter['poseTimeline']
    updated = []
    for frame, row in enumerate(table['rows']):
        point = dict(zip(table['fields'], row, strict=True))
        beam = np.asarray(point['beam'])
        contact = np.asarray(point['contact']) - beam * depth_delta / fit.VOXEL_MM
        center = contact * fit.VOXEL_MM + beam * acquired / 2
        if np.linalg.norm(center - track['maternalPlanes'][frame]['target']) > 1e-6:
            raise ValueError('Depth adjustment displaced the frozen crop center')
        point['contact'] = contact.tolist()
        updated.append([point[column] for column in table['fields']])
    table['rows'] = updated
    pose.update(dict(zip(table['fields'], updated[chapter['evidenceFrame']], strict=True)))
    pose['fieldDepthMm'] = acquired
    chapter['probeTimeline']['base']['fieldDepthMm'] += depth_delta


def assemble(track, base, parts):
    key = track['chapter']['id']
    chapter = deepcopy(base)
    extend_perimeter_depth(track, chapter)
    chapter['parts'] = ['torso', *[parts[part]['id'] for part in CHAPTERS[key]]]
    chapter['requiredParts'] = [parts[part]['id'] for part in CHAPTERS[key] if part != 'fetus']
    if key in ('profile', 'transventricular', 'upper-lip', 'orbits', 'long-spine'):
        chapter['requiredParts'].append(parts['fetus']['id'])
    marks = []
    for label, endpoints, perimeter in measured_spans(track):
        a, b = prior.scan_points(endpoints, chapter['pose'])
        direction = (b - a) / np.linalg.norm(b - a)
        target = {'HC': '@head', 'BPD': '@head', 'AC': '@abdomen', 'FL': '@femur'}[label]
        mark = {'id': label.lower(), 'label': label, 'axis': 'width', 'atMm': float(a[1]),
                'part': parts[target]['id'], 'lineMm': {'point': a.tolist(), 'direction': direction.tolist()}}
        if perimeter is not None:
            mark['perimeter'] = True
            mark['lineMm']['point'] = ((a + b) / 2).tolist()
        marks.append(mark)
    chapter['marks'] = marks
    if key in ('limb-0', 'limb-1', 'limb-2', 'limb-3'):
        region = CHAPTERS[key][-1].replace('-', ' ', 1)
        chapter['observation'] = f'Follow the {region} from the joint toward the paired distal shafts through the sweep.'
    if key == 'limb-0':
        chapter['observation'] = ('Follow the right forearm from the elbow. One shaft cuts the saved plane. '
                                  'Advance one frame to see both shafts.')
    return chapter


def verify_mark(mark, span, section, pose):
    label, endpoints, perimeter = span
    expected = prior.scan_points(endpoints, pose)
    observed = prior.endpoints_on_mesh(section, mark)
    oracle = endpoint_error(expected.tolist(), observed, LIMIT, pose)
    plane_offset = np.asarray(endpoints) - fit.VOXEL_MM * np.asarray(pose['contact'])
    normal = np.cross(pose['width'], pose['beam'])
    oracle['ordinaryEndpointPlaneOffsetsMm'] = np.abs(np.sum(plane_offset * normal, axis=1)).tolist()
    oracle['pass'] &= max(oracle['ordinaryEndpointPlaneOffsetsMm']) <= .0001
    oracle['candidateLengthMm'] = observed.get('lengthMm')
    if perimeter is not None and observed.get('endpointsMm') is not None:
        loops = section['loops']
        largest = max(sum(np.linalg.norm(a - b) for a, b in prior.loop_segments([np.asarray(loop)])) for loop in loops)
        oracle['referencePerimeterMm'] = perimeter
        oracle['candidatePerimeterMm'] = float(largest)
        oracle['perimeterErrorMm'] = float(abs(largest - perimeter))
        oracle['pass'] &= oracle['perimeterErrorMm'] <= LIMIT
    length = oracle.get('candidatePerimeterMm', oracle['candidateLengthMm'])
    return oracle, f'{label} {length:.1f} mm' if length is not None else f'{label} unavailable'


def check_sections(track, chapter, sections, parts, expected):
    by_id = {parts[part]['id']: part for part in CHAPTERS[chapter['id']]}
    pose = chapter['pose']
    results, marks, readings = {}, {}, []
    for key, entry in sections.items():
        part = by_id[key]
        curves = prior.source_loops(expected[part], pose)
        points = np.concatenate(curves) if curves else np.empty((0, 2))
        real = points[prior.in_field(points, pose)]
        observed = prior.runtime_edges(entry['loops'], pose)
        result = contour_error(real, observed, LIMIT)
        if key in chapter['requiredParts']:
            result['pass'] &= bool(len(real)) and entry['status'] == 'section'
        result['runtimeStatus'] = entry['status']
        result['runtimeClosedLoops'] = len(entry['loops'])
        results[key] = result
    for mark, span in zip(chapter['marks'], measured_spans(track), strict=True):
        oracle, reading = verify_mark(mark, span, sections[mark['part']], pose)
        marks[mark['id']] = oracle
        readings.append(reading)
    if readings:
        chapter['measurement'] = ' · '.join(readings)
    failures = [key for key, value in (results | marks).items() if not value['pass']]
    return {'frame': chapter['evidenceFrame'], 'limitMm': LIMIT, 'pass': not failures, 'contours': results, 'calipers': marks,
            'grayscaleSha256': track['grayscaleSha256'], 'labelSha256': track['labelSha256']}, failures


def neighboring_shafts(candidates, parts):
    neighbors = []
    for key in ('limb-0', 'limb-1', 'limb-2', 'limb-3'):
        chapter = candidates[key]
        table = chapter['poseTimeline']
        port = parts[CHAPTERS[key][-1]]['id']
        for frame in (7, 9):
            pose = chapter['pose'] | dict(zip(table['fields'], table['rows'][frame], strict=True))
            neighbors.append({'id': f'{key}-near-{frame}', 'pose': pose, 'parts': [port]})
    return neighbors


def paired_evidence(chapter, saved_sections, cuts, parts, expected, alternate):
    key = chapter['id']
    part = CHAPTERS[key][-1]
    port = parts[part]['id']
    result = []
    for frame in (7, 8, 9):
        if frame == 8:
            pose, section = chapter['pose'], saved_sections[port]
        else:
            alt = f'{key}-near-{frame}'
            pose, section = alternate[alt]['pose'], cuts[alt]['sections'][port]
        points = np.concatenate(prior.source_loops(expected[part], pose))
        oracle = contour_error(points[prior.in_field(points, pose)], prior.runtime_edges(section['loops'], pose), LIMIT)
        result.append({'frame': frame, 'separateShaftCuts': len(section['loops']), **oracle})
    return result, all(row['pass'] for row in result) and any(row['separateShaftCuts'] == 2 for row in result)


def build(args):
    kind = args.kind
    root = args.output
    frozen_path, poses_path = args.frozen / f'{kind}.json', args.frozen / f'{kind}-poses.json'
    data, bases = (json.loads(path.read_bytes()) for path in (frozen_path, poses_path))
    if data['record']['id'] != f'pregnancy-mid-{kind}' or not np.allclose(data['axes'], fit.ROTATION, atol=1e-12):
        raise ValueError('Unexpected case or local-to-maternal rotation')
    if not np.allclose(data['origin'], fit.CENTRE, atol=1e-12):
        raise ValueError('Unexpected maternal translation')
    root.mkdir(parents=True, exist_ok=True)
    keys = list(CHAPTERS)
    held, rejected = {}, {}
    if kind == 'abnormal':
        key = 'biometry-abdomen'
        keys.remove(key)
        data_bytes = subprocess.check_output(['node', HERE / 'abnormal-ac.mjs', frozen_path, args.player], cwd=REPO)
        witness = json.loads(data_bytes)
        if not witness['interrupted']:
            raise ValueError('The abnormal abdominal plane does not reproduce the recorded wall interruption')
        absent = root / 'abnormal-ac.json'
        absent.write_bytes(data_bytes)
        held[key] = {'frame': 8, 'reason': 'The saved AC ellipse crosses the modeled omphalocele membrane and space on the anterior arc. The skin perimeter is incomplete.',
                     'reopen': 'Find and verify a closed abdominal skin contour in a clinically consistent measurement plane while preserving the modeled omphalocele.',
                     'evidence': 'bio-abnormal-ac'}
        rejected[key] = {'frame': 8, 'limitMm': LIMIT, 'pass': False, 'ellipseWitness': witness}
    tracks = {track['chapter']['id']: track for track in data['tracks'] if track['chapter']['id'] in keys}
    if tracks.keys() != set(keys):
        raise ValueError('Owned chapter list differs from the frozen visit')
    parts, paths = {}, {}
    for key in dict.fromkeys(part for ch in keys for part in CHAPTERS[ch]):
        part, path = load_port(key, kind)
        parts[key] = part
        paths[part['id']] = path
    expected = fields(kind)
    candidates = {key: assemble(tracks[key], bases['chapters'][key], parts) for key in keys}
    pin_by_id = {part['id']: part for part in parts.values()}
    pin_by_id['torso'] = bases['torso']
    alternate = {row['id']: row for row in neighboring_shafts(candidates, parts)}
    request = [*candidates.values(), *alternate.values()]
    cuts = prior.runtime_cuts(request, paths, pin_by_id, STUDY, REPO, root / f'{kind}-cut-request.json')
    accuracy = {}
    for key, candidate in candidates.items():
        result, failures = check_sections(tracks[key], candidate, cuts[key]['sections'], parts, expected)
        frozen_depth = tracks[key]['raster']['spanY']
        if candidate['pose']['fieldDepthMm'] != frozen_depth:
            ellipse = tracks[key]['chapter']['measure']
            ellipse = ellipse[0] if isinstance(ellipse, list) else ellipse
            (probe_before, probe_after) = [row['probeTimeline']['base']['fieldDepthMm'] for row in (bases['chapters'][key], candidate)]
            result['depthCrop'] = {'frozenDisplayMm': frozen_depth, 'registeredDisplayMm': candidate['pose']['fieldDepthMm'],
                                   'frozenEllipseClipEachSideMm': max(0, ellipse['radii'][1] - frozen_depth / 2),
                                   'probeDepthBeforeMm': probe_before, 'probeDepthAfterMm': probe_after,
                                   'unchangedCenterAndAxes': True, 'unchangedProbeContact': True}
        if key.startswith('limb-'):
            result['pairedShaftSweep'], pair_pass = paired_evidence(candidate, cuts[key]['sections'], cuts, parts, expected, alternate)
            if not pair_pass:
                failures.append('neighboring paired shaft sections')
                result['pass'] = False
        if failures:
            rejected[key] = result
            held[key] = {'frame': candidate['evidenceFrame'], 'reason': f'Exact saved section or measurement failed for {", ".join(failures)}.',
                         'reopen': 'Qualify the named structures in the frozen plane against each independent 0.5 mm gate and demonstrate visible landmarks.',
                         'evidence': f'bio-{kind}-held'}
        else:
            accuracy[key] = result
    chapters = [value for key, value in candidates.items() if key not in held]
    used = {part for ch in chapters for part in ch['parts']}
    meshes = [bases['torso'], *[part for part in parts.values() if part['id'] in used]]
    sample_probes = (('biometry-head', 'transventricular', '@head'), ('biometry-abdomen', 'axial-spine', '@abdomen'),
                     ('biometry-femur', 'axial-spine', '@femur'), ('right-hand', 'left-hand', 'right-hand'),
                     ('left-foot', 'right-foot', 'left-foot'), ('upper-lip', 'long-spine', 'upper-lip'))
    missing = [{'affected': shot, 'healthy': healthy, 'part': parts[part]['id']}
               for shot, healthy, part in sample_probes if shot in accuracy and healthy in accuracy]
    calipers = {}
    for key, row in accuracy.items():
        if row['calipers']:
            calipers[key] = {}
        for mark_id, mark in row['calipers'].items():
            summary = {'endpointsMm': mark['referenceEndpointsMm'], 'lengthMm': mark['referenceLengthMm']}
            if 'referencePerimeterMm' in mark:
                summary['perimeterMm'] = mark['referencePerimeterMm']
            calipers[key][mark_id] = summary
    fragment = {'parts': meshes, 'chapters': chapters, 'accuracy': accuracy, 'calipers': calipers, 'heldChapters': held,
                'proposedExceptions': [], 'missingMesh': missing, 'evidence': {}}
    if rejected:
        failure = root / f'{kind}-held.json'
        failure.write_text(json.dumps(rejected, indent=2, allow_nan=False) + '\n')
        fragment['evidence'][f'bio-{kind}-held'] = {'path': f'biometry/{failure.name}', 'bundle': 'batch', **claim(failure.read_bytes())}
    if kind == 'abnormal':
        fragment['evidence']['bio-abnormal-ac'] = {'path': 'biometry/abnormal-ac.json', 'bundle': 'batch', **claim(absent.read_bytes())}
    output = root / (kind + '.json')
    output.write_text(json.dumps(fragment, indent=2, allow_nan=False) + '\n')
    print(f'{kind}: {len(chapters)} registered, {len(held)} held, {claim(output.read_bytes())["sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=list(fit.CASES))
    parser.add_argument('frozen', type=Path)
    parser.add_argument('player', type=Path)
    parser.add_argument('output', type=Path)
    build(parser.parse_args())
