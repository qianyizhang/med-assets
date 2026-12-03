"""Replay the first-trimester normal visit from the exact Wave 5B portable player."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import subprocess
import sys
from hashlib import sha256
from importlib import import_module
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from med_assets.artifacts import verify_bytes
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
STUDY = REPO / 'experiments/ultrasound-sweep'
sys.path.insert(0, str(REPO / 'models/pregnancy_first_normal_worked'))
model = import_module('rebuild')
reference = import_module('verify_first')
BASELINE = '18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0'
RECEIPT = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1'
VISIT = 'pregnancy-first-normal'
MM = 1.5
AXES = ['contact', 'width', 'beam']
PARTS = {
    'torso': ('native', 'r03', None, '#b88e76', .18),
    'uterus': ('native', 'r01', 'gland', '#bd778d', .26),
    'amniotic-fluid': ('native', 'r01', 'fluid', '#61b2c3', .12),
    'placenta': ('native', 'r01', 'gland', '#aa82b4', .82),
    'fetus': ('worked', 'r01', 'gland', '#edbf91', .63),
    'umbilical-cord': ('native', 'r02', 'muscle', '#7cc8a0', .92),
    'calvarium': ('worked', 'r01', 'wall', '#ffedbf', .78),
    'falx': ('worked', 'r01', 'wall', '#d6df6d', .92),
    'choroid-plexus': ('worked', 'r01', 'wall', '#f18fa9', .9),
    'nasal-bone': ('worked', 'r01', 'wall', '#ffedbf', .96),
    'spinal-echoes': ('worked', 'r01', 'wall', '#ffedbf', .9),
    'fetal-bladder': ('worked', 'r01', 'fluid', '#68b5c4', .83),
    'stomach': ('worked', 'r01', 'fluid', '#61b2c3', .83),
    'model-heart': ('worked', 'r01', 'wall', '#cf758c', .89),
    'amnion-window': ('nuchal', 'r01', 'wall', '#bda1eb', .52),
    'posterior-skin': ('worked', 'r01', 'wall', '#edbf91', .92),
    'nt-fluid': ('worked', 'r01', 'fluid', '#72c7de', .83),
    'right-arm': ('worked', 'r01', 'gland', '#e69460', .72),
    'left-arm': ('worked', 'r01', 'gland', '#e69460', .72),
    'right-leg': ('worked', 'r01', 'gland', '#e69460', .72),
    'left-leg': ('worked', 'r01', 'gland', '#e69460', .72),
    'cervical-canal': ('limited', 'r01', 'wall', '#e3bd9b', .78),
}
RECORDS = {'native': 'pregnancy_first_ultrasound', 'worked': 'pregnancy_first_normal_worked',
           'nuchal': 'nuchal_translucency_ultrasound', 'limited': 'pregnancy_first_limited_ultrasound'}
CHAPTERS = {
    'plurality': ('uterus', 'amniotic-fluid', 'placenta', 'fetus'),
    'crl': ('fetus', 'nasal-bone'),
    'nt': ('fetus', 'amnion-window', 'posterior-skin', 'nt-fluid'),
    'first-mmode': ('fetus', 'model-heart'),
    'axial-head': ('fetus', 'calvarium', 'falx', 'choroid-plexus'),
    'first-abdomen': ('fetus', 'stomach'),
    'first-bladder': ('fetus', 'fetal-bladder'),
    'first-cord': ('fetus', 'umbilical-cord'),
    'first-profile': ('fetus', 'calvarium', 'nasal-bone'),
    'first-spine': ('fetus', 'spinal-echoes'),
    'limb-0': ('fetus', 'right-arm'),
    'limb-1': ('fetus', 'left-arm'),
    'limb-2': ('fetus', 'right-leg'),
    'limb-3': ('fetus', 'left-leg'),
    'first-placenta': ('uterus', 'amniotic-fluid', 'placenta', 'cervical-canal'),
}
LIMB_OBSERVATIONS = {
    'limb-0': 'Follow the right arm contour from the proximal arm through the elbow to the hand.',
    'limb-1': 'Follow the left arm contour from the proximal arm through the elbow to the hand.',
    'limb-2': 'Follow the right leg contour from the proximal thigh through the knee to the foot.',
    'limb-3': 'Follow the left leg contour from the proximal thigh through the knee to the foot.',
}


def claim(raw):
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def freeze(manifest, player):
    raw = manifest.read_bytes()
    if claim(raw)['sha256'] != BASELINE:
        raise ValueError('The visit requires the exact Wave 5B release manifest')
    receipt = (STUDY / 'gallery-worked/receipt.json').read_bytes()
    if claim(receipt)['sha256'] != RECEIPT:
        raise ValueError('The canonical Worked receipt differs from Wave 5B')
    case_file = STUDY / 'cases/pregnancy/cases.json'
    if claim(case_file.read_bytes())['sha256'] != json.loads(receipt)['inputs'][case_file.relative_to(REPO).as_posix()]:
        raise ValueError('The authoritative case file differs from the frozen Worked input')
    folder = 'worked/cases/pregnancy/'
    checked = {}
    for route, pin in json.loads(raw)['routes'].items():
        if route.startswith(f'/ultrasound-player/{folder}playable') or route.endswith(f'/{VISIT}-sweep.html'):
            data = (player / route.removeprefix('/ultrasound-player/')).read_bytes()
            checked[route] = claim(verify_bytes(data, dict(pin, path=route)))
    frozen = subprocess.check_output(['node', HERE / 'frozen.mjs', player / folder, case_file], cwd=REPO)
    return json.loads(frozen), checked


def load_part(part):
    owner, revision, tissue, color, opacity = PARTS[part]
    record_path = REPO / 'models' / RECORDS[owner] / 'asset.record.json'
    record = load_recipe_asset(record_path)
    rev, = (item for item in record['revisions'] if item['revisionId'] == revision)
    export, = (item for item in rev['exports'] if item['id'] == part)
    if part == 'cervical-canal':
        frame = rev['frame']
        if (frame['case'] != 'authored-pregnancy-12-weeks' or frame['millimetresPerUnit'] != MM
            or frame['convention'] != 'authored-sweep' or frame['units'] != 'scene-unit'
            or frame['axes'] != ['right-handed', '+X right', '+Y anterior', '+Z superior']):
            raise ValueError('Cervical canal differs from the unscaled maternal frame')
    path = REPO / export['path']
    raw = verify_bytes(path.read_bytes(), export)
    label = {'fetus': 'Calibrated fetus', 'nt-fluid': 'Nuchal fluid', 'model-heart': 'Modeled fetal cardiac interface',
             'amnion-window': 'Separate amnion boundary', 'cervical-canal': 'Cervical canal and internal os'}.get(part, part.replace('-', ' ').capitalize())
    spec = {'id': part, 'label': label, 'ref': {'asset': record['assetId'], 'revision': revision, 'export': part,
             'record': record_path.relative_to(REPO).as_posix()}, 'file': part + '.mesh', **claim(raw),
            'tissue': tissue, 'displayOnly': tissue is None, 'color': color, 'opacity': opacity,
            'tint': [int(color[i:i + 2], 16) for i in (1, 3, 5)]}
    return spec, path, decode_mesh(raw, path)


def chapter(track, torso):
    base, raster = track['chapter'], track['raster']
    key, saved = base['id'], base['evidenceFrame']
    planes = track['planes']
    ordinary = np.array([row['contact'] for row in planes])
    beam = np.array([row['beam'] for row in planes])
    width = np.array([row['width'] for row in planes])
    target = np.array([row['target'] for row in planes])
    depth = raster['spanY']
    offset = np.array(outer_contact_offsets(*torso, ordinary / MM, beam))
    fitted = ordinary + offset[:, None] * beam
    residual = np.array(outer_contact_offsets(*torso, fitted / MM, beam))
    error = np.abs(np.sum((fitted - target) * np.cross(width, beam), axis=1))
    if max(abs(residual)) > .02 or max(error) > 1e-6:
        raise ValueError(f'{key} has an off-surface or noncoplanar probe contact')
    fit = [{'frame': i, 'ordinaryContactMm': a.tolist(), 'registeredContactMm': b.tolist(),
            'contactChangeMm': float(d), 'surfaceErrorMm': float(e), 'sameSectionErrorMm': float(p)}
           for i, (a, b, d, e, p) in enumerate(zip(ordinary, fitted, offset, residual, error, strict=True))]
    aspect = {'fieldWidthMm': raster['spanX'], 'fieldDepthMm': depth}
    crop = target - beam * depth / 2
    crop_rows = [[(p / MM).tolist(), w.tolist(), n.tolist()] for p, w, n in zip(crop, width, beam, strict=True)]
    probe_rows = [[(p / MM).tolist(), w.tolist(), n.tolist()] for p, w, n in zip(fitted, width, beam, strict=True)]
    pose = aspect | dict(zip(AXES, crop_rows[saved], strict=True))
    probe = dict(zip(AXES, probe_rows[saved], strict=True)) | {
        'probe': 'curved', 'fieldWidthMm': 2 * raster['halfAperture'],
        'fieldDepthMm': float(np.max(np.linalg.norm(target - fitted, axis=1))) + depth / 2 + 3,
        'sectorHalfAngleDeg': float(np.degrees(np.arctan(raster['tangent']))),
    }
    required = list(CHAPTERS[key])
    result = {name: base[name] for name in ('id', 'title', 'viewImage', 'observation', 'frames', 'evidenceFrame')}
    if key in LIMB_OBSERVATIONS:
        result['observation'] = LIMB_OBSERVATIONS[key]
    if key == 'nt':
        result['observation'] = ('Distinguish the posterior skin from the separate amnion. '
                                 'Place the calipers on the inner borders of the nuchal fluid.')
    result.update({'acquisition': 'runtime-slicer', 'pose': pose, 'stepMm': 0,
                   'poseTimeline': {'fields': AXES, 'rows': crop_rows},
                   'probeTimeline': {'base': probe, 'fields': AXES, 'rows': probe_rows},
                   'parts': ['torso', *required], 'requiredParts': required, 'marks': [], 'exceptions': []})
    if key in ('crl', 'nt'):
        mark_id, part = ('crl', 'fetus') if key == 'crl' else ('nt', 'nt-fluid')
        world = [base['measure'][name] for name in ('b', 'a')]
        a, b = reference.scan_points(world, pose)
        direction = (b - a) / np.linalg.norm(b - a)
        result['marks'] = [{'id': mark_id, 'label': mark_id.upper(), 'part': part,
                            'axis': 'width' if key == 'crl' else 'depth', 'atMm': float(a[1 if key == 'crl' else 0]),
                            'lineMm': {'point': a.tolist(), 'direction': direction.tolist()}}]
        if key == 'crl':
            result['dating'] = {'mark': 'crl', 'formula': 'bmus'}
        else:
            result['nuchal'] = {'mark': 'nt', 'skin': 'posterior-skin', 'amnion': 'amnion-window',
                                'minimumGapMm': .4, 'expectedGapMm': 6.077}
    if key == 'first-mmode':
        result['mmode'] = reference.signal_configuration(track, pose)
    return result, fit


def build(manifest, player, output, target):
    frozen, sources = freeze(manifest, player)
    output.mkdir(parents=True)
    parts, paths, meshes = {}, {}, {}
    for part in PARTS:
        parts[part], paths[part], meshes[part] = load_part(part)
    items = [chapter(track, meshes['torso']) for track in frozen['tracks']]
    cuts = reference.runtime_cuts([ch for ch, _ in items], paths, parts, STUDY, REPO, output / 'cut-request.json')
    result, holds = reference.verify(frozen, items, cuts, meshes)
    result.update({'baselineManifest': BASELINE, 'workedReceiptSha256': RECEIPT, 'sourceRoutes': sources})
    evidence = output / 'accuracy.json'
    evidence.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    active = [ch for ch, _ in items if ch['id'] not in holds]
    config = {
        'coordinates': {'voxelMm': MM, 'rasMmFromVoxel': np.diag([MM, MM, MM, 1]).tolist()},
        'runtimeSource': 'authored-first-trimester-normal', 'mediaRoot': f'wave5d-{VISIT}/',
        'material': {'mode': 'authored-background'}, 'parts': list(parts.values()), 'chapters': active,
    }
    factual = ['plurality', 'crl', 'nt', 'first-mmode', 'axial-head', 'first-abdomen', 'first-bladder', 'first-cord',
               'first-profile', 'first-spine', 'limb-0', 'limb-1', 'limb-2', 'limb-3', 'first-placenta']
    reportable = [item for item in factual if item not in holds]
    if reportable:
        config['reportRequires'] = {'chapters': reportable,
                                    'unavailable': 'The impression is unavailable while a required saved section or measurement cannot be verified.'}
    record = frozen['record']
    record['workedSlicer'] = config
    proposals = [] if 'first-mmode' in holds else [
        {'category': category, 'chapters': ['first-mmode'], 'decision': 'Proposed for morning lead approval',
         'evidence': 'normal-accuracy', 'scope': scope} for category, scope in (
            ('procedural-motion', 'Authored fetal cardiac depth motion along the registered M-line at saved frame 38.'),
            ('signal-measurement', 'Fetal heart rate from three modeled cycles at the registered interface over 1.20 seconds.'),
        )
    ]
    missing = [{'part': part, 'affected': affected, 'healthy': healthy} for part, affected, healthy in (
        ('fetus', 'crl', 'first-placenta'), ('nt-fluid', 'nt', 'crl'), ('posterior-skin', 'nt', 'crl'),
        ('amnion-window', 'nt', 'crl'), ('model-heart', 'first-mmode', 'crl'),
        ('placenta', 'plurality', 'first-abdomen'), ('stomach', 'first-abdomen', 'first-bladder'),
        ('cervical-canal', 'first-placenta', 'first-bladder'),
    ) if affected not in holds and healthy not in holds]
    declaration = {
        'version': 2, 'owner': 'pregnancy', 'familyTitle': '11–14-week scan', 'standaloneSweep': 'pregnancy-fetus',
        'baselineManifest': BASELINE, 'workedReceiptSha256': RECEIPT, 'record': record,
        'approvedExceptions': {}, 'proposedExceptions': proposals, 'heldChapters': holds,
        'verification': {'accuracy': 'normal-accuracy', 'missingMesh': missing}, 'media': {},
        'evidence': {'normal-accuracy': {'path': 'normal/accuracy.json', 'bundle': 'batch', **claim(evidence.read_bytes())}},
    }
    raw = encoded(declaration)
    if len(raw) > 250_000 or raw.count(b'\n') > 2_500:
        raise ValueError('The declaration exceeds the compact budget')
    target.write_bytes(raw)
    print(f'{len(active)} registered, {len(holds)} held; {len(raw)} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('player', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--visit', type=Path, default=HERE / 'visit.json')
    args = parser.parse_args()
    build(args.manifest, args.player, args.output, args.visit)
