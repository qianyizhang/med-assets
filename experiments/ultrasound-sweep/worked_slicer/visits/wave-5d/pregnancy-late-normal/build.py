"""Replay all normal third-trimester worked acquisitions from exact pinned inputs."""

import argparse
import csv
import json
import math
import sys
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
from pathlib import Path

import numpy as np
import trimesh
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from med_assets.artifacts import verify_bytes
from scipy.special import ellipe
from verify_mesh_slicer import contour_error, endpoint_error
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
STUDY = REPO / 'experiments/ultrasound-sweep'
sys.path.insert(0, str(REPO / 'models/pregnancy_late_normal_worked'))
fit = import_module('rebuild')
prior = import_module('worked_slicer.visits.wave-5d.pregnancy-early-normal.reference')
MM = 1.5
LIMIT = .5
WORKED = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1'
AUDIT = '5cff982eac7c54266f12ceccac76a1f9145d313bb1fd5a2ea4683e2f2112a76d'
PLA_SHA = '4b4a175cbd3da5d0e8c2eed6c44a15567213559decc5e0b42d2f6234e3d287e5'
OWNERS = {'native': 'pregnancy_late_ultrasound', 'normal': 'pregnancy_late_normal_worked',
          'artery': 'pregnancy_late_free_loop_artery'}
PARTS = {
    'uterus': ('native', 'maternal-context-r01', 'gland', '#d391ac', .24),
    'amniotic-cavity': ('native', 'r01', 'fluid', '#5daec9', .14),
    'placenta': ('native', 'r04', 'gland', '#bf91da', .78),
    'fetus': ('native', 'r03', 'gland', '#edbf91', .61),
    'cord': ('native', 'r01', 'muscle', '#7cc8a0', .83),
    'cervical-canal': ('native', 'r05', 'wall', '#e3bd9b', .87),
    'maternal-bladder': ('native', 'r05', 'fluid', '#68b5c4', .78),
    'calvarium': ('native', 'r02', 'wall', '#ffedbf', .82),
    'head': ('normal', 'r01', 'wall', '#ffedbf', .66),
    'abdomen': ('normal', 'r01', 'gland', '#edbf91', .59),
    'femur': ('normal', 'r01', 'wall', '#ffedbf', .95),
    'cavum': ('normal', 'r01', 'fluid', '#82c4ea', .83),
    'falx': ('normal', 'r01', 'wall', '#ead998', .87),
    'thalami': ('normal', 'r01', 'gland', '#b18acb', .82),
    'stomach': ('normal', 'r01', 'fluid', '#66bad5', .89),
    'umbilical-vein': ('normal', 'r01', 'lumen', '#80b6d2', .83),
    'vein': ('artery', 'r01', 'lumen', '#75b7df', .81),
    'opposite-artery': ('artery', 'r01', 'lumen', '#bd8177', .77),
    'artery': ('artery', 'r01', 'lumen', '#e4ac79', .91),
}
CHAPTERS = {
    'presentation': ['uterus', 'amniotic-cavity', 'placenta', 'fetus', 'cervical-canal', 'maternal-bladder', 'calvarium'],
    'late-placenta': ['uterus', 'amniotic-cavity', 'placenta', 'fetus', 'cord'],
    'fluid': ['uterus', 'amniotic-cavity', 'placenta', 'fetus', 'cord', 'cervical-canal', 'maternal-bladder'],
    'biometry-head': ['placenta', 'head', 'cavum', 'falx', 'thalami'],
    'biometry-abdomen': ['placenta', 'abdomen', 'stomach', 'umbilical-vein'],
    'biometry-femur': ['placenta', 'femur'],
    'interval-growth': ['placenta', 'head', 'thalami'],
    'ua': ['uterus', 'amniotic-cavity', 'placenta', 'fetus', 'cord', 'vein', 'opposite-artery', 'artery'],
}
REQUIRED = {
    'presentation': ['fetus', 'cervical-canal', 'maternal-bladder', 'calvarium'],
    'late-placenta': ['placenta', 'uterus', 'amniotic-cavity'],
    'fluid': CHAPTERS['fluid'],
    'biometry-head': ['head', 'cavum', 'falx', 'thalami'],
    'biometry-abdomen': ['abdomen', 'stomach', 'umbilical-vein'],
    'biometry-femur': ['femur'], 'interval-growth': ['head', 'thalami'], 'ua': ['artery', 'cord', 'placenta', 'fetus'],
}
TAIL_PATH = REPO / '.artifacts/wave-5d-bundles/pre-dispatch/late-placenta-baseline-28.csv'


def claim(raw):
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def load_part(key):
    owner, revision, tissue, color, opacity = PARTS[key]
    path = REPO / 'models' / OWNERS[owner] / 'asset.record.json'
    data = json.loads(path.read_bytes())
    selected, = (row for row in data['revisions'] if row['revisionId'] == revision)
    port, = (row for row in selected['exports'] if row['id'] == key)
    if (selected['frame']['millimetresPerUnit'] != MM or selected['frame']['case'] != 'authored-pregnancy-32-weeks'):
        raise ValueError(f'Unexpected native maternal registration: {key}')
    source = REPO / port['path']
    raw = verify_bytes(source.read_bytes(), port)
    label = {'placenta': 'Fitted upper anterior placenta', 'amniotic-cavity': 'Amniotic cavity',
             'artery': 'Sampled free-loop umbilical artery', 'opposite-artery': 'Opposite umbilical artery',
             'vein': 'Umbilical vein', 'head': 'Calibrated calvarial circumference', 'abdomen': 'Calibrated abdominal skin',
             'femur': 'Calibrated ossified femoral shaft'}.get(key, key.replace('-', ' ').capitalize())
    part = {'id': key, 'label': label, 'ref': {'asset': data['assetId'], 'record': path.relative_to(REPO).as_posix(),
            'revision': revision, 'export': key}, 'file': key + '.mesh', **claim(raw), 'displayOnly': False,
            'tissue': tissue, 'opacity': opacity, 'color': color, 'tint': [int(color[i:i+2], 16) for i in (1, 3, 5)]}
    return part, source, decode_mesh(raw, source)


def source_fields():
    g = fit.LATE
    head, abdomen = fit.radii(fit.HC, .88), fit.radii(fit.AC, .97)
    fields = {'uterus': g.uterus, 'amniotic-cavity': g.cavity, 'cord': g.cord,
              'cervical-canal': g.cervical_canal, 'maternal-bladder': g.bladder}
    local = {'fetus': g.fetus}
    fields['calvarium'] = lambda xyz: g.sample(xyz, ['calvarium'])['calvarium']
    local['femur'] = fit.femur_field
    local['head'] = lambda xyz: fit.shell_field(xyz, fit.HEAD, head, 29, 0)
    local['abdomen'] = lambda xyz: fit.shell_field(xyz, fit.ABDOMEN, abdomen, 45, 6)
    for key in fit.DONORS:
        centre, axes, original = ((fit.HEAD, head, fit.HEAD_NATIVE) if key in ('cavum', 'falx', 'thalami')
                                   else (fit.ABDOMEN, abdomen, fit.ABDOMEN_NATIVE))
        template_name = key.replace('-', '_')

        def sampled(xyz, centre=centre, axes=axes, original=original, name=template_name):
            x, y, z = xyz
            deformed = (x * original[0] / axes[0], centre[1] + (y-centre[1]) * original[1]/axes[1], z)
            return fit.authored.TEMPLATE_FIELDS[name][0](g.inverse_template(deformed)) * g.scale
        local[key] = sampled
    for key, field in local.items():
        def mapped(xyz, field=field):
            points = fit.local(np.stack(np.broadcast_arrays(*xyz), axis=-1))
            return field(np.moveaxis(points, -1, 0))
        fields[key] = mapped
    return fields


def section_segments(mesh, pose):
    width, beam = [np.asarray(pose[key]) for key in ('width', 'beam')]
    origin = MM * np.asarray(pose['contact'])
    cuts = trimesh.intersections.mesh_plane(mesh, np.cross(width, beam), origin)
    return np.einsum('...j,ij->...i', cuts - origin, [width, beam])


def measured_edges(segments):
    edges = [np.linspace(a, b, max(2, math.ceil(np.linalg.norm(b-a)/.075)), endpoint=False) for a,b in segments]
    return np.concatenate(edges) if edges else np.empty((0, 2))


def spans(segments, lateral):
    a, b = segments[:, 0], segments[:, 1]
    take = (a[:, 0] <= lateral) != (b[:, 0] <= lateral)
    aa, bb = a[take], b[take]
    depths = sorted(aa[:, 1] + (lateral-aa[:, 0]) * (bb[:, 1]-aa[:, 1]) / (bb[:, 0]-aa[:, 0]))
    return list(zip(depths[::2], depths[1::2], strict=True))


def unobstructed(intervals, blockers):
    for near, far in blockers:
        intervals = [piece for a, b in intervals for piece in ((a, min(b, near)), (max(a, far), b))
                     if piece[1] > piece[0] + 1e-6]
    return intervals


def extend_crop(chapter, depth):
    original = chapter['pose']['fieldDepthMm']
    if depth <= original:
        return None
    delta = (depth - original) / 2
    timeline = chapter['poseTimeline']
    for row in timeline['rows']:
        mapped = dict(zip(timeline['fields'], row, strict=True))
        origin = np.asarray(mapped['contact']) - np.asarray(mapped['beam']) * delta / MM
        row[timeline['fields'].index('contact')] = origin.tolist()
    chapter['pose'].update(dict(zip(timeline['fields'], timeline['rows'][chapter['evidenceFrame']], strict=True)))
    chapter['pose']['fieldDepthMm'] = depth
    chapter['probeTimeline']['base']['fieldDepthMm'] += delta
    return {'frozenDisplayDepthMm': original, 'registeredDisplayDepthMm': depth, 'unchangedCentreAxesAndSkinContact': True}


def measured_spans(chapter, track):
    measurement = track['chapter'].get('measure')
    if not measurement:
        return None
    if measurement['type'] == 'ellipse':
        a,b = measurement['radii']
        c = np.asarray(measurement['centre'])
        ends = fit.world([c-[a,0,0],c+[a,0,0]])
        length = float(4*max(a,b)*ellipe(1-(min(a,b)/max(a,b))**2))
        resize = extend_crop(chapter, 2*(b+1))
        if resize:
            chapter['_cropEvidence'] = resize
    else:
        ends = fit.world([measurement['a'], measurement['b']])
        length = None
    p, q = prior.scan_points(ends, chapter['pose'])
    mark_id = measurement['label'].split()[0].lower()
    part = {'hc': 'head', 'ac': 'abdomen', 'fl': 'femur'}[mark_id]
    mark = {'id': mark_id, 'label': mark_id.upper(), 'part': part, 'axis': 'width', 'atMm': float(p[1]),
            'lineMm': {'point': ((p+q)/2).tolist(), 'direction': ((q-p)/np.linalg.norm(q-p)).tolist()}}
    if length is not None:
        mark['perimeter'] = True
    chapter['marks'] = [mark]
    return {'referenceEndpointsMm': [p.tolist(), q.tolist()], 'referencePerimeterMm': length,
            'ordinaryEndpointPlaneOffsetsMm': abs(np.sum((ends-MM*np.asarray(chapter['pose']['contact']))
                                                      *np.cross(chapter['pose']['width'],chapter['pose']['beam']),axis=1)).tolist()}


def select_pocket(chapter, meshes):
    pose = chapter['pose']
    slices = {key: section_segments(meshes[key], pose) for key in CHAPTERS['fluid']}
    width, depth = pose['fieldWidthMm'], pose['fieldDepthMm']
    pitch = depth / (350 - 14)
    columns = (np.arange(500) - 249.5) * pitch
    candidates = {}
    for column, x in enumerate(columns):
        if abs(x) >= width / 2 or abs(x) < pitch * .25:
            continue
        occupied = [span for key, seg in slices.items() if key != 'amniotic-cavity' for span in spans(seg, x)]
        intervals = unobstructed(spans(slices['amniotic-cavity'], x), occupied)
        for a,b in intervals:
            if a < 3*pitch or b > depth - 3*pitch:
                continue
            if not all(any(n <= endpoint <= f for n,f in occupied) for endpoint in (a-1.5*pitch,b+1.5*pitch)):
                continue
            if column not in candidates or b-a > candidates[column][1]-candidates[column][0]:
                candidates[column] = (a,b)
    stable = []
    for column,(a,b) in candidates.items():
        if all(other in candidates and max(abs(a-candidates[other][0]),abs(b-candidates[other][1])) < 1.5
               for other in range(column-2,column+3)):
            stable.append((b-a, column, a, b))
    if not stable:
        return None
    length, column, a,b = max(stable)
    x = float(columns[column])
    probe = chapter['probeTimeline']['base']
    piece = prior.source_points([[x,a],[x,b]], pose)
    relative = piece - MM * np.asarray(probe['contact'])
    angle = np.tan(np.radians(probe['sectorHalfAngleDeg']))
    ahead, lateral = relative@probe['beam'],abs(relative@probe['width'])
    if not np.all((ahead>0)&(ahead<probe['fieldDepthMm'])&(lateral<probe['fieldWidthMm']/2+angle*ahead)):
        return None
    chapter['title'] = 'Selected vertical fluid pocket'
    chapter['observation'] = 'Follow the cord-free line in the saved view between the two visible tissue interfaces.'
    chapter['marks'] = [{'id': 'dvp', 'label': 'DVP', 'part': 'amniotic-cavity', 'axis': 'depth', 'atMm': x, 'scene': True,
                         'clearOf': [key for key in CHAPTERS['fluid'] if key!='amniotic-cavity'],
                         'lineMm': {'point': [x,float((a+b)/2)], 'direction': [0.,1.]}}]
    chapter['measurement'] = f'DVP {length:.1f} mm'
    return {'referenceEndpointsMm': [[x,float(a)],[x,float(b)]], 'referenceLengthMm': float(length),
            'referenceSceneEndpointsMm': piece.tolist(), 'stableWindowRayCount': len(stable),
            'inCropTissueBoundedRayCount': len(candidates), 'rasterPitchMm': pitch, 'selectedLateralMm': x,
            'selectedScope': 'Largest saved visibly bounded interval stable over two adjacent raster columns on each side.',
            'ordinaryLengthMm': 46., 'registeredLengthMm': float(length)}


def ray_hits(mesh, point, direction):
    a, b, c = mesh.triangles.transpose(1,0,2)
    e1,e2 = b-a,c-a
    cross=np.cross(direction,e2)
    det=np.sum(e1*cross,axis=1)
    inv=np.divide(1,det,out=np.zeros_like(det),where=abs(det)>1e-12)
    t=point-a
    u=np.sum(t*cross,axis=1)*inv
    q=np.cross(t,e1)
    v=np.sum(q*direction,axis=1)*inv
    hits=np.sum(e2*q,axis=1)*inv
    return np.unique(np.round(hits[(inv!=0)&(u>=0)&(v>=0)&(u+v<=1)],7))


def inside_on_ray(mesh, point, direction):
    return int(np.count_nonzero(ray_hits(mesh,point,direction)>0)) % 2 == 1


def validate_ua(chapter, result, meshes, old_point):
    mark = chapter['ua']
    p=np.asarray(result['gateRasMm'])
    beam=np.asarray(chapter['pose']['beam'])
    contact=np.asarray(result['contactRasMm'])
    depth=float(np.linalg.norm(p-contact))
    extent=mark['lengthMm']/2
    segment=[p-extent*beam,p+extent*beam]
    artery_hits=ray_hits(meshes['artery'],p,beam)
    interior=inside_on_ray(meshes['artery'],p,beam) and not np.any(abs(artery_hits)<=extent)
    cord_hits=ray_hits(meshes['cord'],p,beam)
    in_cord=inside_on_ray(meshes['cord'],p,beam) and not np.any(abs(cord_hits)<=extent)
    blocked={key:[float(t) for t in ray_hits(meshes[key],contact,beam) if .001<t<depth+extent]
             for key in ['placenta','fetus']}
    alternate={key:{'inside':inside_on_ray(meshes[key],p,beam),'gateHits':int(np.count_nonzero(abs(ray_hits(meshes[key],p,beam))<=extent))}
               for key in ('opposite-artery','vein')}
    negative = inside_on_ray(meshes['cord'],old_point,beam) and not inside_on_ray(meshes['artery'],old_point,beam)
    freq=mark['frequencyMHz']*1e6
    shift=2*freq*(mark['psv']/100)*math.cos(math.radians(result['angleDeg']))/1540
    positive=bool(interior and in_cord and not any(blocked.values()) and not any(v['inside'] or v['gateHits'] for v in alternate.values())
                  and negative and shift<mark['prfHz']/2)
    if not positive:
        raise ValueError('Normal UA finite gate, artery identity, beam clearance or anti-aliasing failed')
    return {'finiteGateEndpointsRasMm':[x.tolist() for x in segment],'arteryIntersectionsFromGateMm':artery_hits.tolist(),
            'wholeCordGateNegativeRasMm':old_point.tolist(),'wholeCordGateNegative':negative,
            'preGateObstructionHits':blocked,'alternateVesselsAtGate':alternate,
            'peakDopplerShiftHz':shift,'nyquistHz':mark['prfHz']/2,'pass':positive}


def sample_ua(chapter, track, steering, torso):
    gate = np.asarray(steering['gateRasMm'])
    beam = np.asarray(steering['beam'])
    width = np.asarray(steering['width'])
    original = np.array([p['target'] for p in track['maternalPlanes']])
    centers = original - original[-1] + gate
    offsets = np.asarray(outer_contact_offsets(*torso, centers / MM, np.repeat(beam[None,:], len(centers), axis=0)))
    contacts = centers + offsets[:,None] * beam
    raster_depth = track['raster']['spanY']
    crop = centers - raster_depth / 2 * beam
    columns = ['contact','width','beam']
    crops = [[(v/MM).tolist(),width.tolist(),beam.tolist()] for v in crop]
    probes = [[(v/MM).tolist(),width.tolist(),beam.tolist()] for v in contacts]
    chapter['pose'].update(dict(zip(columns,crops[-1],strict=True)))
    chapter['poseTimeline'] = {'fields': columns, 'rows': crops}
    probe_base = chapter['probeTimeline']['base'] | dict(zip(columns,probes[-1],strict=True))
    probe_base['fieldDepthMm'] = float(max(-offsets)) + raster_depth/2 + 1
    chapter['probeTimeline'] = {'base': probe_base, 'fields': columns, 'rows': probes}
    a, b = np.array(steering['centerlineRasMm'])
    axis = (b-a)/np.linalg.norm(b-a)
    angle = float(np.degrees(np.arccos(abs(beam@axis))))
    if angle > 60 or np.linalg.norm(contacts[-1]-steering['contactRasMm']) > .01:
        raise ValueError('Node 6 fails the agreed native skin or angular check')
    chapter['ua'] = {'artery': 'artery', 'site': 'node-6', 'gateVoxel': (gate/MM).tolist(),
                     'centerlineVoxel': (np.array([a,b])/MM).tolist(), 'lengthMm': 1.2, 'frequencyMHz': 3.,
                     'prfHz': 5000, 'excludes': ['placenta','fetus'], 'cycles': 4, 'seconds': 1.68, 'psv': 42, 'edv': 16, 'interrupted': False}
    chapter['observation'] = 'Steer the beam through the registered arterial lumen in the free cord loop and inspect four complete pulses.'
    return {'frame': 42, 'selectedSite': 'node-6', 'angleDeg': angle, 'contactRasMm': contacts[-1].tolist(),
            'gateRasMm': gate.tolist(), 'visiblePathMm': float(-offsets[-1]),
            'originalBeamAngleExceeded60': True, 'sourceSite': steering}


def compare(track, chapter, sections, fields, meshes, expected):
    pose = chapter['pose']
    contours = {}
    for key, section in sections.items():
        if key in fields:
            lines = prior.source_loops(fields[key], pose)
            points = np.concatenate(lines) if lines else np.empty((0,2))
        else:
            points = measured_edges(section_segments(meshes[key], pose))
        visible = points[prior.in_field(points, pose)]
        result = contour_error(visible, prior.runtime_edges(section['loops'], pose), LIMIT)
        if key in chapter['requiredParts'] and key not in ('amniotic-cavity','uterus','placenta','fetus','cord','cervical-canal','maternal-bladder'):
            result['pass'] &= bool(len(visible))
        contours[key] = result
    row = {'frame': chapter['evidenceFrame'], 'limitMm': LIMIT, 'contours': contours, 'calipers': {},
           'grayscaleSha256': track['grayscaleSha256'], 'labelSha256': track['labelSha256']}
    if crop := chapter.pop('_cropEvidence', None):
        row['depthCrop'] = crop
    if expected is not None:
        mark, = chapter['marks']
        if mark['id'] == 'dvp':
            sx = mark['atMm']
            parts = {key: spans(section_segments(meshes[key],pose),sx) for key in CHAPTERS['fluid']}
            segment = [(a,b) for a,b in unobstructed(parts['amniotic-cavity'],sum([v for k,v in parts.items() if k!='amniotic-cavity'],[]))
                       if a < mark['lineMm']['point'][1] < b]
            a,b = segment[0]
            measurements = {'status':'measured','endpointsMm':[[sx,float(a)],[sx,float(b)]], 'lengthMm':float(b-a)}
            row['nativeFluidWindow'] = expected
        else:
            measurements = prior.endpoints_on_mesh(sections[mark['part']], mark)
        caliper = endpoint_error(expected['referenceEndpointsMm'], measurements, LIMIT, pose)
        caliper['candidateLengthMm'] = measurements.get('lengthMm')
        if mark.get('perimeter') and measurements['status']=='measured':
            loop = max(sections[mark['part']]['loops'], key=len)
            poly = np.asarray(loop)
            perimeter = float(np.linalg.norm(poly - np.roll(poly,1,axis=0),axis=1).sum())
            caliper['candidatePerimeterMm'] = perimeter
            caliper['referencePerimeterMm'] = expected['referencePerimeterMm']
            caliper['pass'] &= abs(caliper['referencePerimeterMm']-perimeter)<=LIMIT
        caliper.update({key: value for key,value in expected.items() if key.startswith('reference') and value is not None})
        if mark['id']!='dvp' and measurements['status']=='measured':
            value=caliper.get('candidatePerimeterMm',caliper['candidateLengthMm'])
            chapter['measurement'] = f'{mark["label"]} {value:.1f} mm'
        row['calipers'][mark['id']] = caliper
    failures = [key for key,value in (contours|row['calipers']).items() if not value['pass']]
    row['pass'] = not failures
    return row, failures


def records(args):
    frozen = json.loads((args.batch/'frozen/normal.json').read_bytes())
    poses = json.loads((args.batch/'frozen/normal-poses.json').read_bytes())
    record = deepcopy(frozen['record'])
    if record['id']!='pregnancy-late-normal' or not np.allclose(frozen['axes'],fit.ROTATION,atol=1e-12):
        raise ValueError('Normal late coordinates differ from the frozen source')
    raw_audit = args.placenta_audit.read_bytes()
    if sha256(raw_audit).hexdigest()!=AUDIT:
        raise ValueError('Expected the exact 28-row pre-dispatch placenta comparison')
    migration = list(csv.DictReader(raw_audit.decode().splitlines()))
    selected = [row for row in migration if row['unit']==record['id']]
    if len(migration)!=28 or len(selected)!=8:
        raise ValueError('Expected all eight normal placenta baseline uses')
    return frozen, poses, record, selected


def build(args):
    frozen, poses, record, placenta_rows = records(args)
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    parts, files, packed = {}, {}, {}
    available = [key for key,contract in PARTS.items() if contract[0]!='artery' or args.steering]
    for key in available:
        parts[key], files[key], packed[key] = load_part(key)
    if parts['placenta']['sha256']!=PLA_SHA:
        raise ValueError('Expected the exact fitted HRA-derived r04 placenta')
    meshes = {key: trimesh.Trimesh(v*MM, f, process=False) for key,(v,f) in packed.items()}
    active, refs, holds, rejected, accuracy = {}, {}, {}, {}, {}
    ua_evidence = None
    for track in frozen['tracks']:
        name = track['chapter']['id']
        chapter = deepcopy(poses['chapters'][name])
        chapter['parts'] = ['torso', *CHAPTERS[name]]
        chapter['requiredParts'] = REQUIRED[name]
        if name=='ua':
            if args.steering:
                source = json.loads(args.steering.read_bytes())['node-6']
                torso_path = REPO / 'models/pregnancy_late_ultrasound/exports/r06/torso.mesh'
                torso = decode_mesh(torso_path.read_bytes(),torso_path)
                ua_evidence = sample_ua(chapter,track,source,torso)
                ua_evidence['finiteProof'] = validate_ua(chapter,ua_evidence,meshes,np.asarray(track['maternalPlanes'][-1]['target']))
                ua_evidence['steeringSha256'] = claim(args.steering.read_bytes())['sha256']
            else:
                holds[name] = {'frame':42,'evidence':'held-evidence','reason':'Ordinary whole-cord gate and beam do not qualify for arterial velocity or flow.',
                               'reopen':'Qualify the exact shared free-loop artery, true steered gate, finite lumen and unaliased complete visible trace.'}
                rejected[name] = {'frame':42,'scope':'Exact ordinary beam angle above 60° and no registered independent lumen.'}
                continue
        if name=='fluid':
            refs[name] = select_pocket(chapter,meshes)
            if refs[name] is None:
                holds[name] = {'frame':8,'evidence':'held-evidence','reason':'Original 46 mm does not fit the native full tissue-bounded crop.',
                               'reopen':'Qualify a stable, visible native vertical pocket in the acquired plane.'}
                rejected[name]={'frame':8,'scope':'No stable eligible native interval.'}
                continue
        if name in ('biometry-head','biometry-abdomen','biometry-femur'):
            refs[name] = measured_spans(chapter,track)
        if name=='interval-growth':
            chapter['_cropEvidence'] = extend_crop(chapter,2*(fit.radii(fit.HC,.88)[1]+1))
        active[name]=chapter
    tracks = {track['chapter']['id']:track for track in frozen['tracks']}
    cut_parts = {'torso':poses['torso'], **parts}
    cuts = prior.runtime_cuts(list(active.values()),files,cut_parts,STUDY,REPO,output/'cut-request.json')
    fields=source_fields()
    for name, chapter in list(active.items()):
        row, failed = compare(tracks[name],chapter,cuts[name]['sections'],fields,meshes,refs.get(name))
        if failed:
            holds[name]={'frame':chapter['evidenceFrame'],'evidence':'held-evidence',
                         'reason':f'Exact registered geometry fails the saved section gate for {", ".join(failed)}.',
                         'reopen':'Qualify the named anatomy in the original saved section and verify each required endpoint independently.'}
            rejected[name]=row
            del active[name]
        else:
            accuracy[name]=row
    return write_visit(args, frozen, poses, record, placenta_rows, parts, active, holds, rejected, accuracy, ua_evidence)


def write_visit(args, frozen, poses, record, placenta_rows, parts, active, holds, rejected, accuracy, ua_evidence):
    needed = {'biometry-head':'hc','biometry-abdomen':'ac','biometry-femur':'fl'}
    growth = None
    if 'interval-growth' in active and set(needed)<=active.keys():
        inputs = [accuracy[key]['calipers'][mark] for key,mark in needed.items()]
        hc,ac,fl = [row.get('candidatePerimeterMm',row['candidateLengthMm'])/10 for row in inputs]
        efw = math.floor(10**(1.326+.0107*hc+.0438*ac+.158*fl-.00326*ac*fl)+.5)
        active['interval-growth']['measurement'] = f'EFW {efw} g at 32 wk · prior 1190 g at 28 wk'
        accuracy['interval-growth']['hadlock'] = {'hcCm':hc,'acCm':ac,'flCm':fl,'currentGrams':efw,'priorGrams':1190}
        growth = {'chapter':'interval-growth','hc':['biometry-head','hc'],'ac':['biometry-abdomen','ac'],
                  'fl':['biometry-femur','fl'],'priorGrams':1190}
    elif 'interval-growth' in active:
        holds['interval-growth']={'frame':8,'evidence':'held-evidence','reason':'At least one current biometry acquisition could not be qualified.',
                                  'reopen':'Resolve each withheld biometry measurement and recompute Hadlock weight.'}
        rejected['interval-growth']=accuracy.pop('interval-growth')
        del active['interval-growth']
    if ua_evidence and 'ua' in active:
        active['ua']['measurement'] = 'UA PSV 42 cm/s · EDV 16 cm/s'
        accuracy['ua']['registeredGate'] = ua_evidence
    if 'fluid' in active:
        pocket = accuracy['fluid']['nativeFluidWindow']['registeredLengthMm']/10
        value = f'{pocket:.1f} cm'
        record['impression'] = record['impression'].replace('fluid pocket 4.6 cm', f'selected fluid pocket {value}')
        record['views'][0]['measurement'] = f'Registered selected vertical pocket {value}.'
        record['views'][0]['caption'] += ' The registered exercise measures the visible selected pocket in the saved plane.'
    if growth:
        record['impression'] = record['impression'].replace('1970 g',f'{efw} g')
    factual = ['interval-growth','fluid','ua','biometry-head','biometry-abdomen','biometry-femur']
    used = {key for chapter in active.values() for key in chapter['parts']}
    config = {'coordinates': {'voxelMm':MM,'rasMmFromVoxel':np.diag([MM,MM,MM,1]).tolist()},
              'runtimeSource':'pregnancy-late-normal-authored','mediaRoot':'wave5d-pregnancy-late-normal/',
              'material':{'mode':'authored-background'},'parts':[poses['torso'],*[part for key,part in parts.items() if key in used]],
              'chapters':list(active.values())}
    if growth:
        config['growth']=growth
    if set(factual)<=active.keys():
        config['reportRequires']={'chapters':factual,'unavailable':'The impression is unavailable until the registered biometry, fluid, and arterial flow evidence can be verified.'}
    else:
        config['reportHold']='The registered impression is withheld while required source findings remain on the ordinary saved acquisition.'
    record['workedSlicer']=config
    counts = {'placentaComparisonSha256':AUDIT,'allUses':28,'normalUses':placenta_rows,'r04Sha256':PLA_SHA}
    calipers = {}
    for chapter,row in accuracy.items():
        if not row['calipers']:
            continue
        calipers[chapter]={}
        for mark, values in row['calipers'].items():
            sample={'endpointsMm':values['referenceEndpointsMm'],'lengthMm':values['referenceLengthMm']}
            if 'referencePerimeterMm' in values:
                sample['perimeterMm']=values['referencePerimeterMm']
            if 'referenceSceneEndpointsMm' in values:
                sample['sceneEndpointsMm']=values['referenceSceneEndpointsMm']
            calipers[chapter][mark]=sample
    proof = {'version':1,'pass':bool(active) and all(row['pass'] for row in accuracy.values()),'limitMm':LIMIT,
             'chapters':accuracy,'calipers':calipers,'placenta':counts,'nativeProbeFit':poses['contacts'],
             'baselineManifest':frozen['baseline'],'workedReceiptSha256':WORKED,'sourceRoutes':frozen['routes']}
    evidence={}
    for key,filename,payload in [('normal-accuracy','accuracy.json',proof),('held-evidence','held.json',rejected)]:
        if not payload:
            continue
        path=args.output/filename
        raw=(json.dumps(payload,indent=2,allow_nan=False)+'\n').encode()
        path.write_bytes(raw)
        evidence[key]={'path':f'normal/{filename}','bundle':'batch',**claim(raw)}
    proposals=[]
    if 'ua' in active:
        proposals.append({'category':'signal-measurement','chapters':['ua'],'evidence':'normal-accuracy',
                          'decision':'Proposed for morning lead approval',
                          'scope':'Stage-specific finite registered arterial spectral sample at node 6, frame 42, four complete modeled cycles.'})
    checks=[('biometry-head','biometry-femur','head'),('biometry-abdomen','biometry-head','abdomen'),
            ('biometry-femur','biometry-head','femur'),('fluid','biometry-head','cord'),
            ('late-placenta','biometry-abdomen','uterus'),('ua','biometry-head','artery')]
    missing=[{'affected':name,'healthy':healthy,'part':part} for name,healthy,part in checks if name in active and healthy in active]
    declaration={'version':2,'owner':'pregnancy','familyTitle':'Third-trimester growth','standaloneSweep':'pregnancy-late-biometry',
                 'baselineManifest':frozen['baseline'],'workedReceiptSha256':WORKED,'record':record,'approvedExceptions':{},
                 'proposedExceptions':proposals,'heldChapters':holds,'media':{},'evidence':evidence,
                 'verification':{'accuracy':'normal-accuracy','missingMesh':missing}}
    raw=encoded(declaration)
    if len(raw)>250_000 or raw.count(b'\n')>2_500:
        raise ValueError('Compact visit budget exceeded')
    args.visit.write_bytes(raw)
    print(f'{len(active)} active and {len(holds)} held. Visit {claim(raw)["sha256"]}.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--visit',type=Path,default=HERE/'visit.json')
    parser.add_argument('--placenta-audit',type=Path,default=TAIL_PATH)
    parser.add_argument('--steering',type=Path)
    build(parser.parse_args())
