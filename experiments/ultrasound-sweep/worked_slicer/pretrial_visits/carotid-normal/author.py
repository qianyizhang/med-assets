"""Bind two synthetic Doppler teaching stations to exact s1127 packed mesh cuts."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import importlib.util
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[5]
STUDY = REPO / 'experiments/ultrasound-sweep'
SLICER = STUDY / 'worked_slicer'
VISITS = SLICER / 'pretrial_visits'
OWNER = REPO / 'models/carotid_bifurcation_s1127'
WAVE_5B = REPO / 'records/campaigns/ultrasound-refinement/wave-5b/delivery.json'
VASCULAR = STUDY / 'cases/vascular'
sys.path.insert(0, str(STUDY))
from worked_slicer.compact import encoded  # noqa: E402

spec = importlib.util.spec_from_file_location('carotid_recipe', OWNER / 'rebuild.py')
assert spec and spec.loader
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)

SHARED = {
    'wave5c-duplex.js': STUDY / 'carotid-survey/duplex.js',
    'wave5c-doppler.js': VISITS / 'carotid-normal/wave5c-doppler.js',
}


def read(path):
    return json.loads(path.read_bytes())


def identity(path):
    raw = path.read_bytes()
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def centroid(ring):
    x, y = ring.T
    next_x, next_y = np.roll(x, -1), np.roll(y, -1)
    wedge = x * next_y - y * next_x
    center = np.array((np.dot(wedge, x + next_x), np.dot(wedge, y + next_y))) / (3 * wedge.sum())
    area_mm2 = abs(float(wedge.sum())) * recipe.SPACING**2 / 2
    return center, area_mm2


def centers(lumen, levels, is_ica):
    rows = []
    for z in levels:
        loops = recipe.contours(*lumen, z)
        if len(loops) != 1 + is_ica:
            raise ValueError(f'Unexpected number of lumen branches at z={z}')
        # Authored ICA is posterolateral. Select the posterior closed loop.
        ring = min(loops, key=lambda loop: centroid(loop)[0][1]) if is_ica else loops[0]
        point, area_mm2 = centroid(ring)
        rows.append({'centerVoxel': [*point.tolist(), z], 'areaMm2': area_mm2})
    return rows


def unit(vector):
    return vector / np.linalg.norm(vector)


def placement(cuts, degrees, is_ica):
    low, mid, high = (np.asarray(row['centerVoxel']) for row in cuts)
    tangent = unit(high - low)
    posterior = np.array([0, -1, 0])
    inward = unit(posterior - np.dot(tangent, posterior) * tangent)
    angle = np.deg2rad(degrees)
    beam = inward * np.sin(angle) + (-1 if is_ica else 1) * np.cos(angle) * tangent
    width = unit(tangent - np.dot(tangent, beam) * beam)
    contact = mid - 19 / recipe.SPACING * beam
    return {
        'contact': contact.tolist(),
        'width': width.tolist(),
        'beam': beam.tolist(),
        'fieldWidthMm': 22,
        'fieldDepthMm': 38,
    }


def independent_gate_chord(mesh, pose, depth):
    points, faces = mesh
    width, beam = (np.asarray(pose[key]) for key in ('width', 'beam'))
    axes = np.asarray([width, beam, np.cross(width, beam)])
    physical = np.einsum('ni,ji->nj', points - pose['contact'], axes) * recipe.SPACING
    crossings = []
    for first, second in recipe.section(physical, faces, 0):
        if (first[0] < 0) != (second[0] < 0):
            fraction = -first[0] / (second[0] - first[0])
            crossings.append(float(first[1] + (second[1] - first[1]) * fraction))
    crossings.sort()
    return next([near, far] for near, far in zip(crossings[::2], crossings[1::2], strict=True)
                if near < depth < far)


def original_anchors():
    source = (VASCULAR / 'playable-model.js').as_uri()
    js = """import {stations, velocityAt} from SOURCE;
    const normal = velocityAt({kind: 'normal'}, 'Right', 'CCA', stations['distal-cca'].z);
    const plaque = velocityAt({kind: 'abnormal'}, 'Right', 'ICA', stations.jet.z);
    console.log(JSON.stringify([normal, plaque]));"""
    body = js.replace('SOURCE', json.dumps(source), 1)
    result = subprocess.run(['node', '--input-type=module', '-e', body], check=True, capture_output=True)
    anchors = json.loads(result.stdout)
    if anchors != [[72, 16, 58], [207, 67, 58]]:
        raise ValueError('The two original authored Doppler anchor sets changed')
    return anchors


def part(record, entry, *, label, color, tissue, opacity):
    return {
        'id': entry['id'], 'label': label, 'color': color, 'file': entry['id'] + '.mesh',
        **{key: entry[key] for key in ('sha256', 'bytes')},
        'ref': {'record': str((OWNER / 'asset.record.json').relative_to(REPO)),
                'asset': record['assetId'], 'revision': 'r01', 'export': entry['id']},
        'tissue': tissue, 'displayOnly': False, 'opacity': opacity,
    }


def build_declaration(legacy, part_specs, grid, cuts, anchors, evidence, is_ica, baseline):
    name, chapter_id, station, view = (
        ('Proximal right ICA · plaque-window gate', 'right-jet', 'ica-prox', 'carotid-plaque-right-color.svg')
        if is_ica else
        ('Distal right CCA · patent trunk gate', 'right-distal-cca', 'cca-dist', 'carotid-normal-right-spectra.svg')
    )
    comparison = next(item for item in legacy['views'] if item['image'] == view)
    psv, edv, angle = anchors
    waveform = [[0, edv], [0.175, psv], [.27, .62 * psv], [.62, .38 * psv], [1, edv]]
    record = dict(legacy)
    record.update(
        title='Right ICA Doppler pretrial' if is_ica else 'Right CCA Doppler pretrial',
        indication='Technical pretrial of an authored directional Doppler teaching station.',
        summary='Place the modeled PW gate within the registered lumen and use Overlay to view signed color.',
        impression='One scoped modeled waveform. A clinical stenosis grade, a bilateral interpretation and an ICA/CCA ratio are outside this pilot.',
        limitations='The saved plane and direction share the governed s1127 voxel frame. The probe surface and waveform are illustrative. The authored lumen has no acquired velocity or patient-specific diagnostic claim.',
        views=[dict(comparison, caption='Original schematic comparison. The replay shows the pilot registered gate and simulated trace.', measurement='')],
    )
    parts = [spec for i, spec in enumerate(part_specs) if i < 2 or is_ica]
    chapter = {
        'id': chapter_id, 'title': name, 'viewImage': view,
        'observation': 'Doppler color is signed with respect to the probe. The gate, spectrum and values describe the modeled acquisition.',
        'measurement': 'Modeled PW sample',
        'acquisition': 'runtime-slicer', 'frames': 25, 'evidenceFrame': 14,
        'stepMm': 0, 'pose': placement(cuts, angle, is_ica), 'marks': [], 'exceptions': [],
        'requiredParts': [p['id'] for p in parts],
        'doppler': {
            'lumen': 'vessel-lumen',
            **({'plaque': 'carotid-plaque'} if is_ica else {}),
            'gateVoxel': cuts[1]['centerVoxel'],
            'centerlineVoxel': [cuts[0]['centerVoxel'], cuts[2]['centerVoxel']],
            'lengthMm': 1.2, 'frequencyMHz': 5, 'prfHz': 18_000,
            'colorHalfSizeMm': [7, 6],
            'station': {'waveform': waveform, 'side': 'right', 'segment': station,
                        'physiologicalDirection': 'cranial'},
        },
    }
    record['workedSlicer'] = {
        'mediaRoot': 'wave5c-doppler-right/',
        'runtimeSource': 'wave5c-carotid-doppler',
        'coordinates': {'voxelMm': recipe.SPACING, 'rasMmFromVoxel': grid},
        'material': {'mode': 'authored-background'}, 'parts': parts, 'chapters': [chapter],
    }
    return {
        'version': 2,
        'baselineManifest': baseline['packedGallery']['manifest']['sha256'],
        'workedReceiptSha256': baseline['canonicalWorked']['receipt']['sha256'],
        'owner': 'vascular', 'familyTitle': 'Carotid Doppler pretrial', 'standaloneSweep': 'carotid-right',
        'record': record, 'media': {},
        'evidence': {'dopplerGeometry': evidence},
        'modules': {name: {'source': str(path.relative_to(REPO)), **identity(path)}
                    for name, path in SHARED.items()},
        'approvedExceptions': {},
        'proposedExceptions': {
            'authored-pw-envelope': {'category': 'signal-measurement', 'chapters': [chapter_id],
                                     'part': 'Illustrative directional color and PW signal', 'evidence': 'dopplerGeometry'},
            'authored-pulsatility': {'category': 'procedural-motion', 'chapters': [chapter_id],
                                    'part': 'Illustrative arterial pulsatility', 'evidence': 'dopplerGeometry'},
        },
        'verification': {'dopplerGeometry': 'dopplerGeometry'},
    }


def author(bundle):
    baseline = read(WAVE_5B)
    package = load_recipe_asset(OWNER / 'asset.record.json')
    exports = package['revisions'][0]['exports']
    for row in exports:
        if identity(REPO / row['path']) != {key: row[key] for key in ('sha256', 'bytes')}:
            raise ValueError(f"Unexpected packed export identity: {row['id']}")
    lumen = recipe.decode(REPO / next(row['path'] for row in exports if row['id'] == 'vessel-lumen'))
    part_specs = [part(package, row, label=label, color=color, tissue=tissue, opacity=opacity)
                  for row, (label, color, tissue, opacity) in zip(exports, (
                      ('Exterior vessel wall', '#b97a57', 'wall', .30),
                      ('Residual vessel lumen', '#5692ca', 'lumen', .75),
                      ('Eccentric plaque', '#ddba74', 'wall', .88),
                  ), strict=True)]
    grid = exports[0]['voxelGrid']['rasMmFromVoxel']
    originals = {row['id']: row for row in read(VASCULAR / 'cases.json')}
    anchors = original_anchors()
    stations = [('carotid-normal', [387.4, 388.0, 388.6]), ('carotid-plaque', [400.4, 400.9, 401.4])]
    cuts = {name: centers(lumen, levels, index == 1) for index, (name, levels) in enumerate(stations)}
    proof = {
        'source': str(OWNER.relative_to(REPO)), 'meshHashes': {part['id']: part['sha256'] for part in part_specs},
        'spacingMm': recipe.SPACING, 'rasterFromVoxel': grid,
        'legacyWaveformSource': {'path': str((VASCULAR / 'playable-model.js').relative_to(REPO)),
                                 **identity(VASCULAR / 'playable-model.js')},
        'legacyPeakEndDiastolicAngle': dict(zip((name for name, _ in stations), anchors, strict=True)),
        'centroidCuts': cuts,
        'independentGateChordsMm': {
            name: independent_gate_chord(lumen, placement(cuts[name], anchors[index][2], index == 1), 19)
            for index, (name, _) in enumerate(stations)
        },
        'method': 'Area centroids of three packed-mesh transverse sections. The middle centroid pins the gate and the outer pair defines the tangent. Proximal ICA uses the posterior loop.',
    }
    bundle.mkdir(parents=True, exist_ok=True)
    path = bundle / 'doppler-geometry.json'
    path.write_text(json.dumps(proof, indent=2) + '\n')
    evidence = {'path': path.name, **identity(path)}
    for index, (visit, _) in enumerate(stations):
        declaration = build_declaration(originals[visit], part_specs, grid, cuts[visit],
                                        anchors[index], evidence, index == 1, baseline)
        (VISITS / visit / 'visit.json').write_bytes(encoded(declaration))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    args = parser.parse_args()
    author(args.bundle)
