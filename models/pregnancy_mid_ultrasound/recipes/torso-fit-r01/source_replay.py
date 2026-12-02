"""Resolve the exact Gallery input and replay the stock torso and all authored poses."""
import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile

import build_gestational as builder
from delivery import read_poses
from geometry import VOXEL_MM

HERE = Path(__file__).parent
C = Path(os.environ['C'])
PLAYER = C / 'portable/ultrasound-player'
TREE = Path(os.environ['T'])
ROUTES = tuple('pregnancy-mid-' + label for label in ('abdomen', 'brain', 'heart', 'placenta', 'spine-limbs'))
STOCK = 'f4b02d929f4d4944aa320f31c7c14863b2c0b5f7401df54ce8b680e634ccc347'
MANIFEST = '48fcda8b4353996011d8603e51981a344b26ea9c5d0b0dce6018789f8c5bb3e3'
BODY = f'geometry/{STOCK}.mesh'


def identity(data):
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def pretty(obj):
    return json.dumps(obj, indent=2) + '\n'


def write_json(path, obj):
    path.write_text(pretty(obj))


def declaration(path):
    return json.loads(path.read_text().removeprefix('const abdomenTours = ').strip().removesuffix(';'))


def main():
    manifest = (C / 'packed/release/manifest.json').read_bytes()
    assert identity(manifest)['sha256'] == MANIFEST
    official = json.loads(manifest)['routes']
    assert identity((PLAYER / 'abdomen-tours.js').read_bytes()) == {k: official['/ultrasound-player/abdomen-tours.js'][k] for k in ('sha256','bytes')}
    tours = {row['id']: row for row in declaration(PLAYER / 'abdomen-tours.js')}
    model = builder.Gestation('mid')
    torso = model.mesh('torso')
    rebuilt = builder.mesh_bytes(*torso)
    assert identity(rebuilt) == {'sha256': STOCK, 'bytes': 2240384}
    assert rebuilt == (PLAYER / BODY).read_bytes()
    (HERE / 'stock.mesh').write_bytes(rebuilt)
    worked = json.loads((TREE / 'experiments/ultrasound-sweep/gallery-worked/catalog.json').read_text())
    alias = worked['objects'][STOCK]['paths']
    assert alias == ['sweeps/pregnancy-mid-brain/scenes/torso.mesh']
    assert rebuilt == (PLAYER / 'worked' / alias[0]).read_bytes()
    archive = TREE / 'experiments/ultrasound-sweep/gallery-discovery/pregnancy-mid-brain.zip'
    restored = Path(os.environ['R']) / archive.relative_to(TREE)
    receipt_path = archive.parent / 'receipt.json'
    claimed_archive = json.loads(receipt_path.read_text())['packs']['pregnancy-mid-brain']
    assert identity(restored.read_bytes()) == claimed_archive
    with ZipFile(restored) as zipped:
        assert rebuilt == zipped.read(BODY)
    receipt = {'manifest': identity(manifest), 'stock': identity(rebuilt) | {'triangles':len(torso[1])},
               'archive': {str(archive.relative_to(TREE)): identity(restored.read_bytes()), 'member': BODY},
               'workedAlias': alias[0], 'routes': {}}
    pose_dir = HERE / 'poses'
    pose_dir.mkdir(exist_ok=True)
    for track in builder.read_tracks():
        route = track['id']
        if route not in ROUTES:
            continue
        assert track['case'] == 'authored-pregnancy-20-weeks'
        assert track['exterior'] == 'authored-gravid-abdomen' and track['voxelMm'] == VOXEL_MM == 1.5
        tour = tours[route]
        assert tour['meshPaths']['torso'] == BODY and tour['meshSha256']['torso'] == STOCK
        assert 'torso' not in tour['sceneAssets'] and 'torso' not in track.get('rasterSceneAssets', ())
        poses, _, checks = builder.poses(track, model, torso)
        source = PLAYER/'sweeps'/route/'sweep.js'
        serialized = ('const sweep = ' + json.dumps(poses, separators=(',', ':')) + ';\n').encode()
        assert identity(source.read_bytes()) == {k: official[f'/ultrasound-player/sweeps/{route}/sweep.js'][k] for k in ('sha256','bytes')}
        assert serialized == source.read_bytes() and poses == read_poses(source)
        write_json(pose_dir/f'{route}.json', poses)
        receipt['routes'][route] = {'pose':identity(serialized),'poseCount':len(poses),'checks':checks,
            'keyframes':[{k:v for k,v in stop.items() if k in ('frame','label','referenceId','detail')} for stop in tour['keyframes']],
            'nativeTorso': {'path': tour['meshPaths']['torso'], 'sha256': tour['meshSha256']['torso'], 'pin':None},
            'rasterSceneAssets': track.get('rasterSceneAssets',[])}
    assert set(receipt['routes']) == set(ROUTES)
    write_json(HERE/'source-replay.json', receipt)
    print(pretty(receipt))


if __name__ == '__main__':
    main()
