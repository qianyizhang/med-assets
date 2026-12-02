"""Verify the native HRA source bytes and freeze the Worked breast scene frame."""

import argparse
import json
from hashlib import file_digest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def checked(path, expected):
    with path.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError(f'HRA source differs from its owner pin: {path.name}')
    return {'sha256': expected, 'bytes': path.stat().st_size}


def prepare(skin, output):
    breast = read(REPO / 'models/breast_ultrasound/reference.json')
    axilla = read(REPO / 'models/axilla_ultrasound/atlas_reference.json')
    atlas = breast['atlas']
    spacing = breast['millimetresPerUnit']
    if axilla['skin']['sha256'] != breast['skin']['sha256'] or axilla['millimetresPerUnit'] != spacing:
        raise ValueError('Breast and axilla owner pins disagree on source skin or physical scale')
    locked = {
        'subject': 'HRA female breast and axilla teaching sources',
        'coordinates': {'voxelMm': spacing, 'rasMmFromVoxel': [
            [spacing, 0, 0, 0], [0, spacing, 0, 0], [0, 0, spacing, 0], [0, 0, 0, 1],
        ]},
        'material': {'mode': 'authored-background'},
        'skin': {'url': breast['skin']['url'], **checked(skin, breast['skin']['sha256'])},
        'breastAtlas': {'path': atlas['path'], **checked(REPO / atlas['path'], atlas['sha256'])},
        'sceneFrames': ['survey-supine', 'focused-atlas-native', 'axilla-atlas-native'],
    }
    with output.open('x') as stream:
        stream.write(json.dumps(locked, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skin', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    prepare(args.skin, args.output)


if __name__ == '__main__':
    main()
