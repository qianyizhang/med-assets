"""Freeze the native s1233 frame and build the shared Worked abdomen material."""

import argparse
import json
from hashlib import file_digest, sha256
from pathlib import Path

import numpy as np
from build_abdomen import PINS
from build_study import AFFINE, CT_SHA, SHAPE, VOXEL_MM, volume

BLADDER_SHA256 = 'f63fa08855147d03ca992ed02e193ac341d8e13a9a3cd6a86e7fd4448f8fe63f'
MATERIAL = 's1233-material.raw'
OFFSET_HU = -1024
STEP_HU = 8


def prepare(source, output):
    ct = volume(source / 'ct.nii.gz', CT_SHA, '<i2')
    # Column-major storage matches the browser's native x-fastest sampler.
    quantized = np.clip((ct.astype(np.int32) - OFFSET_HU + STEP_HU // 2) // STEP_HU, 0, 255).astype('u1')
    raw = quantized.tobytes(order='F')
    settings = {
        'file': MATERIAL, 'shape': list(SHAPE), 'origin': [0, 0, 0],
        'offsetHu': OFFSET_HU, 'stepHu': STEP_HU, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
    }
    volumes = {'ct.nii.gz': CT_SHA, **{
        f'segmentations/{name}.nii.gz': digest for name, digest in PINS.items()
    }, 'segmentations/urinary_bladder.nii.gz': BLADDER_SHA256}
    for name, digest in volumes.items():
        with (source / name).open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Unexpected s1233 input: {name}')
    frozen = {
        'subject': 's1233',
        'coordinateSystem': {'voxelMm': VOXEL_MM, 'shape': list(SHAPE), 'rasMmFromVoxel': AFFINE.tolist()},
        'volumes': volumes, 'material': settings,
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / MATERIAL).write_bytes(raw)
    (output / 'frozen-s1233.json').write_text(json.dumps(frozen, indent=2, sort_keys=True) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    prepare(args.source, args.output)


if __name__ == '__main__':
    main()
