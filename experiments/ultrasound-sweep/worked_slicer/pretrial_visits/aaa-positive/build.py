"""Regenerate the local AAA pilot from the canonical Wave 5B source routes."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion, map_coordinates
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
SAVED = 14
FRAME_COUNT = 29
VOXELS = 1.5
PREFIX = '/ultrasound-player/worked/'
MANIFEST = '18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0'
WORKED = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1'
POSITIVE = ('sac-maximum', 'sac-long-axis')
COLOR_FRAME = 7
SHARED_SIGNAL = {
    'wave5c-duplex.js': STUDY / 'carotid-survey/duplex.js',
    'wave5c-doppler.js': HERE.parent / 'carotid-normal/wave5c-doppler.js',
}
WINDOWS = {
    'anterior-distal-attempt': (-4, 0, 'Anterior distal attempt', 'aaa-indeterminate-anterior.svg'),
    'lateral-distal-repeat': (38, 36, 'Repeat from the left lateral window', 'aaa-indeterminate-retry.svg'),
}

PARTS = {
    'aaa-outer-wall': ('aaa_thrombus_s1233', 'r01', 'aaa-outer-wall', 'Aneurysm wall', 'wall', '#c96351'),
    'mural-thrombus': ('aaa_thrombus_s1233', 'r01', 'mural-thrombus', 'Posterior mural thrombus', 'nodule', '#dbae65'),
    'aaa-lumen': ('aaa_thrombus_s1233', 'r01', 'aaa-lumen', 'Residual patent lumen', 'lumen', '#789dc4'),
    'aorta': ('aorta', 'ultrasound-r01', 'aorta-screening', 'Distal aortic boundary', 'wall', '#c96351'),
    'ivc': ('ivc_s1233', 'screening-r01', 'screening', 'Inferior vena cava', None, '#789dc4'),
    'vertebrae': ('thoracolumbar_vertebrae_s1233', 'r01', 'vertebrae', 'Thoracolumbar vertebrae', None, '#c5b58d'),
    'torso': ('skin', 's1233-aortic-screening-fit-r01', 'torso', 'Fitted screening torso', None, '#d7aa8e'),
}


def read(path):
    return json.loads(path.read_bytes())


def claim(raw):
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def prepared(pilot, path):
    return {'path': path.relative_to(pilot).as_posix(), **claim(path.read_bytes())}


def verify(raw, expected):
    if any(expected[key] != value for key, value in claim(raw).items()):
        raise ValueError('AAA source payload differs from its exact pin')


def source(release, portable, relative):
    route = PREFIX + relative
    index = release['routes'][route]
    raw = (portable / route.removeprefix('/ultrasound-player/')).read_bytes()
    verify(raw, index)
    return raw


def asset(part):
    model, revision, export, label, tissue, color = PARTS[part]
    record = REPO / 'models' / model / 'asset.record.json'
    data = load_recipe_asset(record)
    selected, = [row for row in data['revisions'] if row['revisionId'] == revision]
    identity, = [row for row in selected['exports'] if row['id'] == export]
    local = REPO / identity['path']
    raw = local.read_bytes()
    verify(raw, identity)
    return dict(
        id=part, label=label, ref=dict(
            asset=data['assetId'], record=record.relative_to(REPO).as_posix(), revision=revision, export=export,
        ), file=f'{part}.mesh', sha256=identity['sha256'], bytes=identity['bytes'],
        displayOnly=tissue is None, tissue=tissue, color=color,
        opacity=.34 if part == 'torso' else .75,
        **({'tint': [219, 174, 101]} if part == 'mural-thrombus' else {}),
    ), raw


def mesh(raw):
    n, m = struct.unpack_from('<II', raw)
    if len(raw) != 8 + 12 * (n + m):
        raise ValueError('Unexpected packed mesh length')
    positions = np.frombuffer(raw, '<f4', n * 3, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, '<u4', m * 3, 8 + 12 * n).reshape(-1, 3)
    return Trimesh(positions, faces, process=False)


def section(body, pose):
    contact, width, beam = map(np.asarray, (pose['contact'], pose['width'], pose['beam']))
    edges = mesh_plane(body, np.cross(width, beam), contact) - contact
    return edges @ np.array([width, beam]).T * VOXELS


def outer_chord(edges, axis, at):
    a, b = edges[:, 0], edges[:, 1]
    along = {'width': 0, 'depth': 1}[axis]
    cross = 1 - along
    hit = (a[:, cross] > at) != (b[:, cross] > at)
    a, b = a[hit], b[hit]
    if not len(a):
        raise ValueError('The designated line misses the registered wall')
    hits = a[:, along] + (b[:, along] - a[:, along]) * (at - a[:, cross]) / (b[:, cross] - a[:, cross])
    return [float(hits.min()), float(hits.max())]


def sampled_maximum(edges, axis):
    cross = {'width': 1, 'depth': 0}[axis]
    low, high = edges[:, :, cross].min(), edges[:, :, cross].max()
    candidates = np.linspace(low, high, 513)[1:-1]
    winner = max(candidates, key=lambda at: np.ptp(outer_chord(edges, axis, at)))
    return float(winner), float(np.ptp(outer_chord(edges, axis, winner)))


def color_probe(poses, lumen):
    """Derive a separate in-plane color steering pose without moving the saved measuring beam."""
    reference = poses[COLOR_FRAME]
    contact, width, beam = map(np.asarray, (reference['contact'], reference['width'], reference['beam']))
    contour = section(lumen, reference)
    centers = [
        contact + (width * at + beam * np.mean(outer_chord(contour, 'depth', at))) / VOXELS
        for at in (-8, 0, 8)
    ]
    vector = centers[-1] - centers[0]
    flow = vector / np.linalg.norm(vector)
    angle = np.arctan2(flow @ width, flow @ beam)
    steered = angle - np.deg2rad(52 if angle <= np.pi / 2 else 128)
    if not 0 < abs(steered) < np.deg2rad(40):
        raise ValueError('Required AAA color steering exceeds the bounded pilot angle')
    for index, current in enumerate(poses[:SAVED]):
        weight = max(0., 1. - abs(index - COLOR_FRAME) / COLOR_FRAME)
        cosine, sine = np.cos(steered * weight), np.sin(steered * weight)
        current['width'] = (cosine * width - sine * beam).tolist()
        current['beam'] = (sine * width + cosine * beam).tolist()
    steering = poses[COLOR_FRAME]
    delta = (centers[1] - contact) * VOXELS
    local_width, local_depth = delta @ steering['width'], delta @ steering['beam']
    chord = outer_chord(section(lumen, steering), 'depth', local_width)
    if abs(local_width) > steering['fieldWidthMm'] / 2 or not chord[0] + 1 < local_depth < chord[1] - 1:
        raise ValueError('Steered AAA color sample gate misses the patent channel')
    return dict(
        frame=COLOR_FRAME, lumen='aaa-lumen', colorOnly=True, plaque='mural-thrombus',
        gateVoxel=centers[1].tolist(), centerlineVoxel=[centers[0].tolist(), centers[-1].tolist()],
        lengthMm=1.4, frequencyMHz=3, prfHz=12_000, colorHalfSizeMm=[12, 16],
        station=dict(waveform=[[0, 28], [.19, 83], [.36, 35], [1, 28]], segment='infrarenal AAA',
                     physiologicalDirection='caudal'),
    ), {
        'beamToCenterlineAngleDeg': float(np.rad2deg(np.arccos(abs(flow @ steering['beam'])))),
        'gateLateralDepthMm': [float(local_width), float(local_depth)],
        'independentLumenChordMm': chord,
    }


def external_measurements(wall, saved_poses, marks):
    chambers = {}
    for key, chapter_marks in marks.items():
        plane = section(wall, saved_poses[key])
        measurements = {}
        for mark in chapter_marks:
            low, high = outer_chord(plane, mark['axis'], mark['atMm'])
            endpoints = [[mark['atMm'], depth] for depth in (low, high)] if mark['axis'] == 'depth' else [
                [width, mark['atMm']] for width in (low, high)
            ]
            measurements[mark['id']] = {'endpointsMm': endpoints, 'lengthMm': high - low}
        chambers[key] = measurements
    return chambers


def pose(row):
    return {
        'contact': row['contact'], 'width': row['width'], 'beam': row['beam'],
        'fieldWidthMm': 172, 'fieldDepthMm': 218,
    }


def timeline(poses):
    base = poses[SAVED]
    fields = [name for name in base if any(current[name] != base[name] for current in poses)]
    return {'pose': base, 'poseTimeline': {'fields': fields, 'rows': [[row[name] for name in fields] for row in poses]}}


def chapter(id_, title, observation, image, poses, parts, required, marks, **extra):
    return dict(
        id=id_, title=title, observation=observation, viewImage=image, acquisition='runtime-slicer',
        frames=FRAME_COUNT, evidenceFrame=SAVED, parts=parts, requiredParts=required, marks=marks,
        exceptions=[], stepMm=0, **timeline(poses), **extra,
    )


def mark(id_, label, axis, at):
    return dict(id=id_, label=label, axis=axis, atMm=at, part='aaa-outer-wall')


def positive(pilot, material, coordinates, legacy, parts, raw_meshes):
    case = next(row for row in read(STUDY / 'cases/vascular/cases.json') if row['id'] == 'aaa-positive')
    wall = mesh(raw_meshes['aaa-outer-wall'])
    old_short = [pose(frame) for frame in legacy[POSITIVE[0]]['frames']]
    old_long_width = legacy[POSITIVE[1]]['frames'][SAVED]['width']
    survey = [sampled_maximum(section(wall, row), 'depth') for row in old_short]
    peak = max(range(len(survey)), key=lambda frame: survey[frame][1])
    ap_line, _ = survey[peak]
    width_line, _ = sampled_maximum(section(wall, old_short[peak]), 'width')
    source_indices = np.r_[np.linspace(0, peak, SAVED + 1), np.linspace(peak, FRAME_COUNT - 1, SAVED + 1)[1:]]
    contacts = np.array([row['contact'] for row in old_short])
    poses = {
        POSITIVE[0]: [
            dict(old_short[peak], contact=[
                float(np.interp(position, np.arange(FRAME_COUNT), values)) for values in contacts.T
            ])
            for position in source_indices
        ],
        POSITIVE[1]: [],
    }
    for short in poses[POSITIVE[0]]:
        long_contact = np.asarray(short['contact']) + ap_line / VOXELS * np.asarray(short['width'])
        poses[POSITIVE[1]].append(dict(short, width=old_long_width, contact=long_contact.tolist()))
    flow_probe, flow_witness = color_probe(poses[POSITIVE[1]], mesh(raw_meshes['aaa-lumen']))
    marks = {
        'sac-maximum': [mark('ap', 'AP outer wall', 'depth', ap_line),
                        mark('transverse', 'Transverse outer wall', 'width', width_line)],
        'sac-long-axis': [mark('ap-long', 'AP outer wall', 'depth', 0)],
    }
    native = {key: row[SAVED] for key, row in poses.items()}
    numbers = external_measurements(wall, native, marks)
    transverse = numbers['sac-maximum']['transverse']['lengthMm']
    ap = numbers['sac-maximum']['ap']['lengthMm']
    long_ap = numbers['sac-long-axis']['ap-long']['lengthMm']
    if abs(ap - long_ap) > .001:
        raise ValueError('The two saved AP views no longer sample the same physical line')
    required = ['aaa-outer-wall', 'mural-thrombus', 'aaa-lumen']
    sections = {
        key: {part: int(len(section(mesh(raw_meshes[part]), native[key]))) for part in required}
        for key in native
    }
    if any(not count for by_part in sections.values() for count in by_part.values()):
        raise ValueError('AAA sac section is missing a registered compartment')
    image_names = ('aaa-positive-sac.svg', 'aaa-positive-long.svg')
    summary = f'Positive modeled screen. Infrarenal sac measures {ap:.1f} mm AP and {transverse:.1f} mm transverse on its external wall, including the mural thrombus. The anterior residual channel remains patent.'
    case['views'] = [
        dict(row, measurement=(f'{ap:.1f} mm AP × {transverse:.1f} mm transverse' if row['image'] == image_names[0]
                               else f'{long_ap:.1f} mm AP outer wall'),
             caption='The existing schematic is historical. Read the registered outer-wall measurements beside it.')
        for row in case['views'] if any(row['image'].endswith(name) for name in image_names)
    ]
    case['summary'] = 'Compare the registered transverse and longitudinal views of one authored sac. Measure its exterior and distinguish the residual channel from the mural thrombus.'
    case['impression'] = summary
    case['limitations'] = 'The lesion is an authored teaching variant in the s1233 frame. Native material supplies background context. The ordinary AAA visit retains its original 43 × 46 mm schematic exercise and all other stations.'
    witness = pilot / 'aaa/positive-reference.json'
    witness.write_text(json.dumps({
        'baselineManifestSha256': MANIFEST,
        'reference': 'Independent triangle-plane and outer-wall scanline intersections of the pinned authored mesh.',
        'frame': SAVED, 'legacyMillimetres': {'ap': 43, 'transverse': 46},
        'winningLegacyPoseIndex': peak,
        'sampledMaximumApByLegacyPoseMm': [value for _, value in survey],
        'savedPoses': native, 'sections': sections, 'calipers': numbers,
        'colorProbe': dict(flow_probe, **flow_witness),
        'sharedApChordDifferenceMm': abs(ap - long_ap), 'authoredCutLimitMm': .5,
    }, indent=2) + '\n')
    config = dict(
        coordinates=coordinates, runtimeSource='s1233-registered-aaa', mediaRoot='wave5c-aaa-positive/',
        material=material, parts=parts,
        chapters=[
            chapter(key, title, observation, image, poses[key], [part['id'] for part in parts], required,
                    marks[key], measurement=measurement, **({'colorProbe': flow_probe} if key == POSITIVE[1] else {}))
            for key, title, observation, image, measurement in (
                ('sac-maximum', 'Maximum sac in transverse',
                 'Measure the external wall across the residual channel and posterior mural thrombus.',
                 image_names[0], f'{ap:.1f} mm AP × {transverse:.1f} mm transverse'),
                ('sac-long-axis', 'Registered fore-to-aft diameter in long axis',
                 'The shared AP beam crosses the exact same outer-wall endpoints after rotating to long axis.',
                 image_names[1], f'{long_ap:.1f} mm AP outer wall'),
            )
        ],
        reportSummary=dict(requires=list(POSITIVE), unavailable='The recorded maximum is unavailable while a required sac shell is missing.'),
    )
    case['workedSlicer'] = config
    return case, witness


def declaration(case, pilot, material, witness):
    return dict(
        version=2, owner='vascular', familyTitle='Abdominal aortic aneurysm', standaloneSweep='aortic-screening',
        baselineManifest=MANIFEST, workedReceiptSha256=WORKED, record=case, approvedExceptions={},
        media={material['file']: prepared(pilot, pilot / 'aaa' / material['file'])},
        evidence={'native-acquisition': prepared(pilot, witness)},
    )


def surface_contact(triangles, target, beam):
    """Find the outward intersection against the fitted skin triangles."""
    outward = -beam
    first = triangles[:, 1] - triangles[:, 0]
    second = triangles[:, 2] - triangles[:, 0]
    h = np.cross(outward, second)
    determinant = np.einsum('ij,ij->i', first, h)
    valid = abs(determinant) > 1e-8
    divisor = np.where(valid, determinant, 1)
    offset = target - triangles[:, 0]
    q = np.cross(offset, first)
    u = np.einsum('ij,ij->i', offset, h) / divisor
    v = np.einsum('ij,j->i', q, outward) / divisor
    distances = np.einsum('ij,ij->i', second, q) / divisor
    intersections = distances[valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (distances > 20)]
    if not len(intersections):
        raise ValueError('The native AAA probe does not meet the fitted skin')
    return target + intersections.min() * outward


def window_pose(aorta, skin_triangles, axial_voxel, yaw_deg, tilt_deg):
    yaw, tilt = np.deg2rad([yaw_deg, tilt_deg])
    width = np.array([-np.cos(yaw), -np.sin(yaw), 0])
    beam = np.array([np.sin(yaw) * np.cos(tilt), -np.cos(yaw) * np.cos(tilt), -np.sin(tilt)])
    local = aorta.vertices[abs(aorta.vertices[:, 2] - axial_voxel) < 2]
    x, y = (local[:, :2].min(0) + local[:, :2].max(0)) * .5
    target = np.array([x, y, axial_voxel])
    contact = surface_contact(skin_triangles, target, beam)
    return dict(
        contact=contact.tolist(), width=width.tolist(), beam=beam.tolist(),
        fieldWidthMm=172, fieldDepthMm=218,
    )


def shadow_frame(body, gas, origin, declaration):
    depth_mm = declaration['fieldDepthMm']
    pitch = depth_mm / 336
    lateral, depth = np.meshgrid((np.arange(500) - 249.5) * pitch, (np.arange(350) - 6.5) * pitch)
    contact, width, beam = map(np.asarray, (declaration['contact'], declaration['width'], declaration['beam']))
    world = contact[:, None, None] + (
        width[:, None, None] * lateral + beam[:, None, None] * depth
    ) / VOXELS
    field = (np.abs(lateral) <= declaration['fieldWidthMm'] / 2) & (depth >= 0) & (depth <= depth_mm)
    interface = map_coordinates(gas, world - origin[:, None, None], order=1, prefilter=False) >= .5
    blocked = np.maximum.accumulate(interface & field, axis=0)
    aorta = np.zeros(lateral.shape, dtype=bool)
    for (x0, y0), (x1, y1) in section(body, declaration):
        if y0 != y1:
            aorta ^= ((y0 > depth) != (y1 > depth)) & (lateral < x0 + (x1 - x0) * (depth - y0) / (y1 - y0))
    target = aorta & field
    if target.sum() < 200 or (target & (~blocked | interface)).any():
        raise ValueError(f"Native gas does not obscure the entire saved distal target ({int((target & ~blocked).sum())} exposed pixels)")
    sample = np.argwhere(binary_erosion(target & blocked & ~interface))
    cohort = sample[np.linspace(0, len(sample) - 1, 16, dtype=int)]
    used_columns = np.flatnonzero(target.any(axis=0))
    first_echo = np.argmax(interface[:, used_columns] & field[:, used_columns], axis=0)
    echo_source = world[:, first_echo, used_columns].mean(axis=1)
    return {
        'unshadowedCounterfactualPixels': int(target.sum()),
        'exposedTargetPixels': int((target & ~blocked).sum()),
        'firstOccludingEchoCenterVoxel': echo_source.tolist(),
        'hiddenSamplesMm': [[float(lateral[row, col]), float(depth[row, col])] for row, col in cohort],
    }


def indeterminate(pilot, material, coordinates, shadow, legacy, parts, raw_meshes):
    case = next(row for row in read(STUDY / 'cases/vascular/cases.json') if row['id'] == 'aaa-indeterminate')
    raw = (pilot / 'aaa' / shadow['file']).read_bytes()
    gas = np.frombuffer(raw, 'u1').reshape(shadow['shape'], order='F').astype(np.float32)
    origin = np.asarray(shadow['origin'])
    aorta = mesh(raw_meshes['aorta'])
    skin = mesh(raw_meshes['torso']).triangles
    frames = {}
    candidate = []
    details = {}
    for (id_, (yaw, tilt, title, image)) in WINDOWS.items():
        poses = [window_pose(aorta, skin, height, yaw, tilt) for height in np.linspace(159.7, 160.3, FRAME_COUNT)]
        frames[id_] = [shadow_frame(aorta, gas, origin, current) for current in poses]
        # The original saved legacy pose is a negative test of the handoff's
        # premise that its already rendered shadow would bind to the native gas.
        try:
            shadow_frame(aorta, gas, origin, pose(legacy[id_]['frames'][SAVED]))
        except ValueError as failure:
            details[id_] = {'legacyPoseRejection': str(failure)}
        else:
            raise ValueError('An expected legacy shadow negative test passed')
        details[id_]['pose'] = poses[SAVED]
        candidate.append(chapter(
            id_, title, 'Bowel gas interrupts the distal aortic window. No distal AP measurement is available.',
            image, poses, [part['id'] for part in parts], ['aorta'], [], shadow=shadow,
            measurement='Distal AP diameter withheld',
        ))
    echoes = [by_frame[SAVED]['firstOccludingEchoCenterVoxel'] for by_frame in frames.values()]
    shift = np.linalg.norm(np.diff(np.array(echoes), axis=0)) * VOXELS
    if shift < 3:
        raise ValueError('The distal retry must have a distinctly located native gas return')
    witness = pilot / 'aaa/indeterminate-reference.json'
    witness.write_text(json.dumps({
        'baselineManifestSha256': MANIFEST,
        'source': 'Canonical s1233 bowel-gas mask derived from native CT and bowel segmentation.',
        'maskSha256': sha256(raw).hexdigest(), 'frame': SAVED, 'targetAxialVoxel': 160,
        'savedFirstOccludingEchoShiftMm': float(shift), 'windows': details, 'frames': frames,
    }, indent=2) + '\n')
    images = {row['viewImage'] for row in candidate}
    case['views'] = [row for row in case['views'] if row['image'] in images]
    case['summary'] = 'Two separately registered approaches obscure the same distal aortic target behind a native gas barrier.'
    case['impression'] = ('Indeterminate modeled screen. Both distal attempts remain obscured, so the distal wall-to-wall diameter and complete maximum are withheld. '
                          'The ordinary tour preserves the separate visible proximal and mid stations.')
    case['limitations'] = ('The original distal poses did not reproduce their modeled shadows against the native gas mask. '
                           'This pilot re-registers the anterior and lateral windows against the same distal target.')
    case['workedSlicer'] = dict(
        coordinates=coordinates, runtimeSource='s1233-registered-aaa', mediaRoot='wave5c-aaa-indeterminate/',
        material=material, parts=parts, chapters=candidate,
    )
    return case, witness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release_manifest', type=Path)
    parser.add_argument('portable_player', type=Path)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    if sha256(args.release_manifest.read_bytes()).hexdigest() != MANIFEST:
        raise ValueError('Expected the canonical Wave 5B packed manifest')
    release = read(args.release_manifest)
    legacy = json.loads(source(release, args.portable_player, 'tours/aaa/aaa-positive.scene.json'))
    previous = read(STUDY / 'worked_slicer/visits/abdomen-limited-pancreas/visit.json')
    reference = previous['record']['workedSlicer']
    material = reference['material']
    raw = source(release, args.portable_player, f"cases/organs/abdomen-s1233/{material['file']}")
    verify(raw, material)
    (args.bundle / 'aaa').mkdir(parents=True, exist_ok=True)
    (args.bundle / 'aaa' / material['file']).write_bytes(raw)
    part_ids = ('aaa-outer-wall', 'mural-thrombus', 'aaa-lumen', 'ivc', 'vertebrae', 'torso')
    parts, raw_meshes = zip(*(asset(id_) for id_ in part_ids), strict=True)
    case, witness = positive(args.bundle, material, reference['coordinates'],
                             legacy, list(parts), dict(zip(part_ids, raw_meshes, strict=True)))
    candidate = declaration(case, args.bundle, material, witness)
    candidate['modules'] = {
        name: {'source': path.relative_to(REPO).as_posix(), **claim(path.read_bytes())}
        for name, path in SHARED_SIGNAL.items()
    }
    candidate['proposedExceptions'] = [{
        'chapters': ['sac-long-axis'], 'category': 'signal-measurement',
        'evidence': 'native-acquisition',
        'scope': 'Illustrative color direction within the lumen at the frame 7 steering probe.',
    }]
    (HERE / 'visit.json').write_bytes(encoded(candidate))
    shadow = next(row['shadow'] for row in reference['chapters'] if row.get('shadow'))
    gas_path = f"cases/organs/abdomen-s1233/{shadow['file']}"
    gas = source(release, args.portable_player, gas_path)
    verify(gas, previous['media'][shadow['file']])
    (args.bundle / 'aaa' / shadow['file']).write_bytes(gas)
    legacy = json.loads(source(release, args.portable_player, 'tours/aaa/aaa-indeterminate.scene.json'))
    part_ids = ('aorta', 'ivc', 'vertebrae', 'torso')
    parts, raw_meshes = zip(*(asset(id_) for id_ in part_ids), strict=True)
    case, witness = indeterminate(args.bundle, material, reference['coordinates'], shadow,
                                  legacy, list(parts), dict(zip(part_ids, raw_meshes, strict=True)))
    candidate = declaration(case, args.bundle, material, witness)
    candidate['media'][shadow['file']] = prepared(args.bundle, args.bundle / 'aaa' / shadow['file'])
    candidate['proposedExceptions'] = [{
        'chapters': list(WINDOWS), 'category': 'acoustic-phenomenon',
        'evidence': 'native-acquisition', 'scope': 'The two separately registered gas-limited distal attempts.',
    }]
    (HERE.parent / 'aaa-indeterminate/visit.json').write_bytes(encoded(candidate))


if __name__ == '__main__':
    main()
