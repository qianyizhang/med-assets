"""Check the saved worked first-trimester cuts independently of Node sectioning."""

import base64
import math
from importlib import import_module

import numpy as np
import pregnancy_anatomy as native
import trimesh
from verify_mesh_slicer import contour_error, endpoint_error

import rebuild as model

previous = import_module('worked_slicer.visits.wave-5d.pregnancy-early-normal.reference')
scan_points = previous.scan_points
source_points = previous.source_points
runtime_edges = previous.runtime_edges
runtime_cuts = previous.runtime_cuts
source_loops = previous.source_loops
endpoints_on_mesh = previous.endpoints_on_mesh
in_field = previous.in_field
chord_roots = previous.chord_roots
MM = model.VOXEL_MM
LIMIT = .5
# Independent saved internal-os and distal canal landmarks in native maternal mm.
CERVICAL_OS = np.array([0, 1, -36.36])
CERVICAL_DISTAL = np.array([0, -14, -53])


def scaled(field):
    def at(xyz):
        x, y, z = xyz
        return field((x, y, z / model.SCALE))
    return at


def ellipse(part):
    centre, radii = model.ELLIPSOIDS[part]
    return lambda xyz: native.ellipsoid(xyz, centre, radii)


def limb(index):
    return lambda xyz: model.limb_field(xyz, index)


FIELDS = {name: scaled(native.FIELDS[name.replace('-', '_')][0]) for name in model.DONORS if name != 'fetus'}
FIELDS.update({
    'fetus': lambda xyz: model.fetal_field(xyz, model.landmarks()),
    'uterus': native.uterus, 'amniotic-fluid': native.cavity, 'placenta': native.placenta,
    'umbilical-cord': native.cord, 'nt-fluid': model.nuchal, 'posterior-skin': lambda xyz: model.nuchal(xyz, skin=True),
    'cervical-canal': lambda xyz: native.tapered_segment(xyz, CERVICAL_OS, CERVICAL_DISTAL, 1.05, 1.35),
    **{part: ellipse(part) for part in model.ELLIPSOIDS}, **{part: limb(index) for part, index in model.LIMBS.items()},
})


def signal_configuration(track, pose):
    lateral = float(scan_points(track['chapter']['target'], pose)[0])
    near, _ = chord_roots(FIELDS['model-heart'], pose, lateral)
    count = track['chapter']['signal']
    trace = np.asarray(track['signal']['normalizedDepth'])
    offset = 8.8 * (trace - trace[-1])
    return {'part': 'model-heart', 'lateralMm': lateral, 'depthMm': near,
            'amplitudeMm': math.ceil(offset.max() * 100) / 100,
            'minMotionMm': math.floor(offset.min() * 100) / 100, 'motionScaleMm': 8.8,
            'cycles': count['cycles'], 'seconds': count['seconds']}


def exact_mesh_cut(mesh, pose):
    vertices, faces = mesh
    width, beam = [np.asarray(pose[k]) for k in ('width', 'beam')]
    plane_origin = np.asarray(pose['contact']) * MM
    segments = trimesh.intersections.mesh_plane(trimesh.Trimesh(vertices * MM, faces, process=False),
                                                np.cross(width, beam), plane_origin)
    sampled = [np.linspace(a, b, max(2, math.ceil(np.linalg.norm(b - a) / .075)), endpoint=False) for a, b in segments]
    return scan_points(np.concatenate(sampled), pose) if sampled else np.empty((0, 2))


def compare_sections(chapter, sections, meshes):
    pose = chapter['pose']
    result = {}
    for part, section in sections.items():
        if part == 'amnion-window':
            source = exact_mesh_cut(meshes[part], pose)
        else:
            lines = source_loops(FIELDS[part], pose)
            source = np.concatenate(lines) if lines else np.empty((0, 2))
        observed = runtime_edges(section['loops'], pose)
        result[part] = contour_error(source[in_field(source, pose)], observed, LIMIT)
        result[part]['pass'] &= bool(result[part]['referenceSamples'])
    return result


def verify_calipers(track, chapter, sections):
    marks = chapter['marks']
    if not marks:
        return {}
    mark, = marks
    pose = chapter['pose']
    original = track['chapter']['measure']
    expected_world = [original['b'], original['a']]
    expected = scan_points(expected_world, pose)
    observed = endpoints_on_mesh(sections[mark['part']], mark)
    endpoints = endpoint_error(expected.tolist(), observed, LIMIT, pose)
    if observed.get('lengthMm') is None:
        return {mark['id']: endpoints}
    size = observed['lengthMm']
    endpoints['candidateLengthMm'] = size
    endpoints['ordinaryEndpointsRasMm'] = expected_world
    residual = np.abs(FIELDS[mark['part']](np.asarray(expected_world).T))
    endpoints['independentAuthoredEndpointFieldResidualMm'] = residual.tolist()
    endpoints['pass'] &= bool(max(residual) < LIMIT)
    if mark['id'] == 'crl':
        days = math.floor(8.052 * math.sqrt(1.037 * size) + 23.73 + .5)
        endpoints['bmusDatingDays'] = days
        endpoints['pass'] &= days == 87 and round(size, 1) == 60.0
        chapter['measurement'] = f'CRL {size:.1f} mm · {days} days ({days // 7} wk {days % 7} d)'
    else:
        endpoints['pass'] &= round(size, 1) == 1.5
        chapter['measurement'] = f'NT {size:.1f} mm'
    return {mark['id']: endpoints}


def signal(track, chapter, sections, meshes):
    mark, pose = chapter['mmode'], chapter['pose']
    lateral = mark['lateralMm']
    source = chord_roots(FIELDS['model-heart'], pose, lateral)
    line = {'lineMm': {'point': [lateral, 0], 'direction': [0, 1]}}
    observed = endpoints_on_mesh(sections['model-heart'], line)
    negative = endpoints_on_mesh(sections['model-heart'], {'lineMm': {'point': [lateral + 6, 0], 'direction': [0, 1]}})
    result = {'sampledTissue': track['signal']['sample'], 'fieldReferenceChordMm': source,
              'candidateChordMm': observed.get('endpointsMm'), 'offHeartStatus': negative['status']}
    if not observed.get('endpointsMm'):
        return result | {'pass': False}
    errors = np.abs(np.array(observed['endpointsMm'])[:, 1] - source).tolist()
    trace = np.asarray(track['signal']['normalizedDepth'])
    displacement = mark['motionScaleMm'] * (trace - trace[-1])
    vertices = meshes['model-heart'][0] * MM
    beam = np.asarray(pose['beam'])
    max_out = max(float(FIELDS['fetus']((vertices + motion * beam).T).max()) for motion in displacement)
    depths = np.array(source)[:, None] + displacement
    probe = chapter['probeTimeline']['base']
    world = source_points(np.stack([np.full_like(depths, lateral), depths], axis=-1), pose)
    offset = world - MM * np.asarray(probe['contact'])
    along = np.sum(offset * probe['beam'], axis=2)
    across = np.sum(offset * probe['width'], axis=2)
    margin = probe['fieldWidthMm'] / 2 + along * np.tan(np.radians(probe['sectorHalfAngleDeg'])) - abs(across)
    visible = np.all((depths >= 0) & (depths <= pose['fieldDepthMm']) & (along >= 0)
                     & (along <= probe['fieldDepthMm']) & (margin > 0))
    bpm = mark['cycles'] * 60 / mark['seconds']
    chapter['measurement'] = f'{bpm:.0f} bpm · {mark["cycles"]} cycles in {mark["seconds"]:.2f} s'
    result.update({'endpointErrorsMm': errors, 'bpm': bpm, 'cycles': mark['cycles'], 'seconds': mark['seconds'],
                   'registeredExcursionMm': [float(displacement.min()), float(displacement.max())],
                   'maximumFetalFieldResidualMm': max_out, 'entireExcursionVisible': bool(visible),
                   'minimumApertureMarginMm': float(margin.min()), 'motionSamples': len(displacement),
                   'pass': bool(max(errors) <= LIMIT and negative['status'] == 'unavailable' and visible
                                and max_out < 0 and bpm == 150 and result['sampledTissue'] == 'model heart')})
    return result


def body_coupling(chapter, sections):
    pose = chapter['pose']
    shell = sections['fetus']
    cord = sections['umbilical-cord']
    # Work along the single insertion line at calibrated fetal z. The native
    # cord stays under the maternal/placental fit while the endpoint overlaps.
    line_x = float(scan_points([0, 10, 2 * model.SCALE], pose)[0])
    line = {'lineMm': {'point': [line_x, 0], 'direction': [0, 1]}}
    wall = endpoints_on_mesh(shell, line)
    loop = endpoints_on_mesh(cord, line)
    if not (wall.get('endpointsMm') and loop.get('endpointsMm')):
        return {'pass': False, 'fetusChord': wall, 'cordChord': loop}
    f0, f1 = [y for _, y in wall['endpointsMm']]
    c0, c1 = [y for _, y in loop['endpointsMm']]
    overlap = min(f1, c1) - max(f0, c0)
    return {'pass': bool(overlap > 0), 'overlapMm': float(overlap), 'cordChordMm': [c0, c1], 'fetusChordMm': [f0, f1]}


def nuchal_separation(chapter, sections):
    mark, = chapter['marks']
    x = mark['lineMm']['point'][0]
    line = {'lineMm': {'point': [x, 0], 'direction': [0, 1]}}
    chords = {key: endpoints_on_mesh(sections[key], line) for key in ('nt-fluid', 'posterior-skin', 'amnion-window')}
    if any('endpointsMm' not in row for row in chords.values()):
        return {'pass': False, 'chords': chords}
    depths = {key: [y for _, y in row['endpointsMm']] for key, row in chords.items()}
    skin_seam = depths['posterior-skin'][0] - depths['nt-fluid'][1]
    gap = depths['amnion-window'][0] - depths['posterior-skin'][1]
    guard = chapter['nuchal']
    return {'pass': bool(abs(skin_seam) <= .1 and gap >= guard['minimumGapMm']
                         and abs(gap - guard['expectedGapMm']) <= LIMIT), 'chordsMm': depths,
            'fluidToSkinSeamMm': skin_seam, 'distinctSkinToAmnionGapMm': gap}


def internal_os(chapter, sections):
    pose, part = chapter['pose'], sections['cervical-canal']
    lateral, depth = scan_points(CERVICAL_OS, pose)
    direction = np.asarray(pose['beam'])
    width = np.asarray(pose['width'])
    departure = abs(float((CERVICAL_OS - MM * np.asarray(pose['contact'])) @ np.cross(width, direction)))
    chord = endpoints_on_mesh(part, {'lineMm': {'point': [float(lateral), 0], 'direction': [0, 1]}})
    probe = chapter['probeTimeline']['base']
    offset = CERVICAL_OS - MM * np.asarray(probe['contact'])
    gate_depth = offset @ probe['beam']
    gate_lateral = abs(offset @ probe['width'])
    margin = probe['fieldWidthMm'] / 2 + gate_depth * np.tan(np.radians(probe['sectorHalfAngleDeg'])) - gate_lateral
    cavity_contours = np.concatenate(source_loops(native.cavity, pose))
    cavity_gap = float(np.min(np.linalg.norm(cavity_contours - [lateral, depth], axis=1)))
    in_crop = bool(abs(lateral) < pose['fieldWidthMm'] / 2 and 0 < depth < pose['fieldDepthMm'])
    crosses_room = bool(0 < gate_depth < probe['fieldDepthMm'] and margin > 0)
    visible = False
    if chord['status'] == 'measured':
        a, b = [point[1] for point in chord['endpointsMm']]
        visible = bool(a < depth < b)
    return {'pass': bool(visible and in_crop and crosses_room and cavity_gap <= LIMIT and departure <= LIMIT),
            'sourceInternalOsRasMm': CERVICAL_OS.tolist(), 'sourceCavityContourGapMm': cavity_gap,
            'distanceToSavedPlaneMm': departure, 'savedImageLocationMm': [float(lateral), float(depth)],
            'visibleCanalChordMm': chord.get('endpointsMm'), 'insideSector': crosses_room,
            'registeredPartVisibleAtOs': visible, 'sectorMarginAtOsMm': float(margin)}


def frozen_witness(track, names):
    labels = np.frombuffer(base64.b64decode(track['labels']), dtype=np.uint8)
    counts = np.bincount(labels)
    return {'graySha256': track['grayscaleSha256'], 'labelSha256': track['labelSha256'],
            'labelPixels': {name: int(counts[i]) for i, name in enumerate(names[:len(counts)]) if i and counts[i]}}


def verify(frozen, items, cuts, meshes):
    chapters, holds, rejected, endpoints = {}, {}, {}, {}
    for track, (chapter, fits) in zip(frozen['tracks'], items, strict=True):
        key = chapter['id']
        sections = cuts[key]['sections']
        contours = compare_sections(chapter, sections, meshes)
        calipers = verify_calipers(track, chapter, sections)
        row = {'frame': chapter['evidenceFrame'], 'limitMm': LIMIT, 'contours': contours, 'calipers': calipers,
               'frozenRaster': frozen_witness(track, frozen['tissueNames']), 'probeFit': fits}
        if key == 'nt':
            row['separation'] = nuchal_separation(chapter, sections)
        if key == 'first-cord':
            row['insertion'] = body_coupling(chapter, sections)
        if key == 'first-placenta':
            row['internalOs'] = internal_os(chapter, sections)
        if key == 'first-mmode':
            row['mmode'] = signal(track, chapter, sections, meshes)
        failures = [part for part, check in (contours | calipers).items() if not check['pass']]
        failures.extend(item for item in ('separation', 'insertion', 'mmode', 'internalOs') if item in row and not row[item]['pass'])
        row['pass'] = not failures
        if failures:
            rejected[key] = row
            holds[key] = {'frame': row['frame'], 'reason': f'Saved section or measurement failed for {", ".join(failures)}.',
                          'evidence': 'normal-accuracy',
                          'reopen': 'Qualify the named geometry against the frozen plane and preserve the original finding through the registered runtime.'}
        else:
            chapters[key] = row
            endpoints[key] = {mark: {'endpointsMm': check['referenceEndpointsMm'],
                                    'lengthMm': check['referenceLengthMm']} for mark, check in calipers.items()}
    return {'version': 1, 'limitMm': LIMIT, 'pass': bool(chapters) and all(row['pass'] for row in chapters.values()),
            'chapters': chapters, 'calipers': endpoints, 'heldEvidence': rejected}, holds
