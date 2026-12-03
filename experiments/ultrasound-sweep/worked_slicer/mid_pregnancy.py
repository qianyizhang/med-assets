"""Freeze a shared physical crop and probe seat for each 20-week chapter."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from med_assets.artifacts import repo_file, verify_bytes

from .compact import encoded
from .overlay import REPO

MM = 1.5
COLUMNS = ['contact', 'width', 'beam']
TORSO_REVISIONS = {'mid': 'torso-fit-r01', 'late': 'r06'}


def torso_part(stage):
    record = f'models/pregnancy_{stage}_ultrasound/asset.record.json'
    owner = load_recipe_asset(repo_file(REPO, record))
    revision, = (row for row in owner['revisions'] if row['revisionId'] == TORSO_REVISIONS[stage])
    mesh, = (row for row in revision['exports'] if row['id'] == 'torso')
    path = repo_file(REPO, mesh['path'])
    data = verify_bytes(path.read_bytes(), mesh)
    part = {
        'id': 'torso', 'label': 'Fitted maternal exterior', 'file': 'torso.mesh',
        'ref': {'asset': owner['assetId'], 'record': record,
                'revision': revision['revisionId'], 'export': 'torso'},
        'sha256': mesh['sha256'], 'bytes': mesh['bytes'], 'tissue': None, 'displayOnly': True,
        'skin': True, 'opacity': .32, 'color': '#b79580',
    }
    return part, decode_mesh(data, path)


def placement(track, torso, axes, origin):
    legacy, raster = track['chapter'], track['raster']
    saved = legacy['evidenceFrame']
    targets, contacts, widths, beams = (
        np.array([row[field] for row in track['maternalPlanes']], dtype=float)
        for field in ('target', 'contact', 'width', 'beam')
    )
    if legacy.get('vaginal'):
        raise ValueError('This pose recipe expects an external probe')
    shifts = np.asarray(outer_contact_offsets(*torso, contacts / MM, beams))
    seated = contacts + shifts[:, None] * beams
    errors = np.asarray(outer_contact_offsets(*torso, seated / MM, beams))
    plane_errors = np.abs(np.sum((seated - targets) * np.cross(widths, beams), axis=1))
    if np.max(np.abs(errors)) > .02 or np.max(plane_errors) > 1e-5:
        raise ValueError(f'Off-surface or off-plane probe: {legacy["id"]}')
    crop = targets - beams * raster['spanY'] / 2
    crop_rows = np.stack((crop / MM, widths, beams), axis=1).tolist()
    probe_rows = np.stack((seated / MM, widths, beams), axis=1).tolist()
    pose = dict(zip(COLUMNS, crop_rows[saved], strict=True),
                fieldWidthMm=raster['spanX'], fieldDepthMm=raster['spanY'])
    depth = float(np.max(np.sum((targets - seated) * beams, axis=1))) + raster['spanY'] / 2
    probe = dict(zip(COLUMNS, probe_rows[saved], strict=True),
                 probe='curved', fieldWidthMm=2 * raster['halfAperture'], fieldDepthMm=depth,
                 sectorHalfAngleDeg=float(np.rad2deg(np.arctan(raster['tangent']))))
    chapter = {key: legacy[key] for key in ('id', 'title', 'observation', 'viewImage', 'frames', 'evidenceFrame')}
    chapter.update(acquisition='runtime-slicer', stepMm=0, pose=pose,
                   poseTimeline={'fields': COLUMNS, 'rows': crop_rows},
                   probeTimeline={'base': probe, 'fields': COLUMNS, 'rows': probe_rows}, marks=[], exceptions=[])
    if shadow := legacy.get('shadow'):
        chapter['acousticWindow'] = {
            'targetMm': (axes @ shadow['target'] + origin).tolist(), 'shiftMm': shadow['shift'],
            'halfWidthMm': shadow['width'], 'startMm': -legacy['span'] * .30, 'spread': .19,
        }
    proof = {'maxContactErrorMm': float(np.max(np.abs(errors))), 'maxPlaneErrorMm': float(np.max(plane_errors)),
             'savedContactShiftMm': float(shifts[saved]), 'contactShiftsMm': shifts.tolist()}
    return chapter, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frozen', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    sample = json.loads(args.frozen.read_bytes())
    part, mesh = torso_part(sample['record']['family'].removeprefix('pregnancy-'))
    axes, origin = np.array(sample['axes']), np.array(sample['origin'])
    chapters, proofs = {}, {}
    for track in sample['tracks']:
        key = track['chapter']['id']
        chapters[key], proofs[key] = placement(track, mesh, axes, origin)
    args.output.write_bytes(encoded({'torso': part, 'chapters': chapters, 'contacts': proofs}))


if __name__ == '__main__':
    main()
