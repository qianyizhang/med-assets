"""Small portable volume writers; no medical-imaging package required."""
import argparse, gzip, hashlib, struct
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np

def write_nifti(path, data, affine, *, mtime=None):
    """NIfTI-1 single-file little-endian; data index order (i,j,k), RAS mm sform."""
    data=np.asarray(data)
    if data.dtype==np.uint8: code,bits,dt=2,8,'u1'
    else: code,bits,dt=16,32,'<f4'
    h=bytearray(352)
    struct.pack_into('<i',h,0,348)
    struct.pack_into('<8h',h,40,data.ndim,*data.shape,*([1]*(7-data.ndim)))
    struct.pack_into('<hh',h,70,code,bits)
    spacing=np.linalg.norm(np.asarray(affine)[:3,:3],axis=0)
    struct.pack_into('<8f',h,76,1,*spacing,*([1]*4))
    struct.pack_into('<f',h,108,352)
    struct.pack_into('<f',h,112,1)
    h[123]=2 # spatial units mm
    desc=b'SYNTHETIC teaching geometry; arbitrary intensity; not clinical'
    h[148:148+len(desc)]=desc
    struct.pack_into('<hh',h,252,0,2) # no qform; aligned anatomical (synthetic model) sform
    for row in range(3):struct.pack_into('<4f',h,280+16*row,*affine[row])
    h[344:348]=b'n+1\0'
    with gzip.GzipFile(filename=path, mode='wb', mtime=mtime, compresslevel=9) as f:f.write(h);f.write(data.astype(dt).tobytes(order='F'))

def write_nrrd(path,data,affine, *, mtime=None):
    data=np.asarray(data);dt='uint8' if data.dtype==np.uint8 else 'float'
    directions=' '.join('('+','.join(str(float(v)) for v in affine[:3,j])+')' for j in range(3))
    origin='('+','.join(str(float(v)) for v in affine[:3,3])+')'
    head=f'NRRD0005\n# SYNTHETIC teaching example, not acquired imaging\ntype: {dt}\ndimension: 3\nspace: right-anterior-superior\nsizes: '+ ' '.join(map(str,data.shape))+f'\nspace directions: {directions}\nkinds: domain domain domain\nendian: little\nencoding: gzip\nspace units: "mm" "mm" "mm"\nspace origin: {origin}\n\n'
    raw=data.astype('u1' if dt=='uint8' else '<f4').tobytes(order='F')
    Path(path).write_bytes(head.encode()+gzip.compress(raw, compresslevel=9, mtime=mtime))


def export_volumes(output):
    source = Path(__file__).resolve().parent
    ledger = source.parents[3] / 'sources/imports/SHA256SUMS'
    prefix = source.relative_to(source.parents[3]).as_posix() + '/'
    pins = {name.removeprefix(prefix): digest for digest, name in
            (line.split('  ', 1) for line in ledger.read_text().splitlines()) if name.startswith(prefix)}
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh volume export directory')
    archive = source / 'synthetic_volumes.npz'
    if hashlib.sha256(archive.read_bytes()).hexdigest() != pins[archive.name]:
        raise ValueError('Hydrate the original synthetic_volumes.npz before export')
    # The original gzip timestamps are part of the issued file identities.
    volumes = [('structure_labels', 'labels', 'labels', 1792511784),
               ('ct_like_arbitrary_contrast', 'ct_like', 'ct', 1792511784),
               ('mri_like_bright_blood', 'mri_like', 'mri', 1792511785)]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp, np.load(archive) as data:
        stage = Path(tmp) / 'volumes'
        (stage / 'web').mkdir(parents=True)
        for stem, key, channel, timestamp in volumes:
            values = data[key]
            affine = data['voxel_to_RAS_mm']
            write_nifti(stage / (stem + '.nii.gz'), values, affine, mtime=timestamp)
            write_nrrd(stage / (stem + '.nrrd'), values, affine, mtime=timestamp)
            raw = values if key == 'labels' else np.rint(values * 255).astype(np.uint8)
            (stage / 'web' / (channel + '.uint8.raw')).write_bytes(raw.tobytes(order='F'))
        for file in stage.rglob('*'):
            if file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() != pins[file.relative_to(stage).as_posix()]:
                raise ValueError(f'Export differs from the original import: {file.name}')
        stage.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Export all nine synthetic heart volume derivatives')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        export_volumes(args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
