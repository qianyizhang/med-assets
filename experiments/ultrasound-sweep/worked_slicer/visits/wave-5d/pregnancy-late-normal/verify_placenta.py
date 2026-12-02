"""Verify the same fitted r04 placenta and cord relation on the late-normal timelines."""

import argparse
import json
from pathlib import Path

import build
import numpy as np
import trimesh
from verify_mesh_slicer import contour_error


def verify(visit, output):
    config = json.loads(visit.read_bytes())['record']['workedSlicer']
    authority = build.REPO/'models/pregnancy_late_ultrasound/placenta-geometry.json'
    source = json.loads(authority.read_bytes())
    part, path, unpacked = build.load_part('placenta')
    if (part['sha256'] != source['export']['sha256'] or part not in config['parts']
        or source['source']['sha256'] != '7f9f215f810003fddc76ede225f051dc7014c67216e804403a4632d628ad82aa'):
        raise ValueError('The visit differs from the reviewed HRA-derived port')
    placenta = trimesh.Trimesh(unpacked[0]*build.MM,unpacked[1],process=False)
    f = build.fit.LATE
    endpoint = f.cord_path[-1]
    direction = f.rotation[:,1]
    hits = build.ray_hits(placenta,endpoint,direction)
    near,far = max(t for t in hits if t<0),min(t for t in hits if t>0)
    if min(-near,far)<=0 or not build.inside_on_ray(placenta,endpoint,direction):
        raise ValueError('The exact native cord no longer enters the fitted placental shell')
    clearance = float(np.min(f.fetus(f.local_coordinates(placenta.vertices.T))))
    if clearance <= 0:
        raise ValueError('The fitted placenta intersects the authored fetal field')
    requests = []
    for chapter in config['chapters']:
        if 'placenta' not in chapter['parts']:
            raise ValueError(f'Missing exact r04 in {chapter["id"]}')
        table = chapter['poseTimeline']
        saved = chapter['evidenceFrame']
        for frame in range(max(0,saved-2),min(chapter['frames'],saved+3)):
            pose = chapter['pose'] | dict(zip(table['fields'],table['rows'][frame],strict=True))
            requests.append({'id':f'{chapter["id"]}/{frame}','pose':pose,'parts':['placenta']})
    cuts = build.prior.runtime_cuts(requests,{'placenta':path},{'placenta':part},build.STUDY,build.REPO,output/'placenta-cut-request.json')
    qualifications = {}
    for check in requests:
        key, pose = check['id'], check['pose']
        source_points = build.measured_edges(build.section_segments(placenta,pose))
        target = build.prior.runtime_edges(cuts[key]['sections']['placenta']['loops'],pose)
        evidence = contour_error(source_points[build.prior.in_field(source_points,pose)],target,build.LIMIT)
        if not evidence['pass']:
            raise ValueError(f'R04 placental registration differs on {key}')
        qualifications[key] = evidence
    result = {'asset':part['ref'],'sha256':part['sha256'],'upstreamReview':build.claim(authority.read_bytes()),
              'upstreamHra':source['source'],'sampledFetalFieldClearanceMm':clearance,
              'cordAttachmentRasMm':endpoint.tolist(),'nearestAnteriorRayExitMm':float(min(-near,far)),
              'savedAndAdjacentCuts':qualifications,'pass':True}
    (output/'placenta-registration.json').write_text(json.dumps(result,indent=2)+'\n')
    print(f'Verified r04 placement, native cord entry and {len(requests)} saved and neighboring cuts')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('visit',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    verify(args.visit,args.output)
