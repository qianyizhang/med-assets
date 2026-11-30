#!/usr/bin/env python3
"""Download-only check for the exact retained FDI31 package; no LFS operations."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'lib'))
sys.path.insert(0, str(ROOT / 'transport/tools'))
from fetch_asset import fetch_asset, route_name  # noqa: E402
from med_assets.artifacts import unique_keys, verify_bytes  # noqa: E402
from med_assets.glb import accessor_view, decode_single_buffer  # noqa: E402

EVIDENCE = ROOT / 'reviews/swirendo_fdi31/2026-10-27-interface-locked/evidence-index.json'
EVIDENCE_SHA256 = '6c6244b4d95e78804e28e90a76c53217e7d991cb1b57db76882893cbe95904cd'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def claim_for(entry):
    return {'path': (EVIDENCE.parent / entry['file']).relative_to(ROOT).as_posix(),
            'sha256': entry['sha256'], 'bytes': entry['bytes']}


def download(claim, cache):
    name = claim['path']
    filename = route_name(ROOT, claim['sha256'], claim['bytes'], name)
    cached = fetch_asset(cache, name, claim['sha256'], claim['bytes'], download_name=filename)
    data = verify_bytes(cached.read_bytes(), claim)
    if name.endswith('.glb'):
        valid = len(data) >= 20 and struct.unpack_from('<4sII', data) == (b'glTF', 2, len(data))
    else:
        valid = (name.endswith('.png') and len(data) >= 24
                 and data[:16] == b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
                 and all(struct.unpack_from('>II', data, 16)))
    require(valid, 'Unmatched FDI31 file signature or header')
    return data


def consume(folder, claims):
    """Parse the actual materialized GLB using the existing reader, not a render."""
    for claim in claims:
        verify_bytes((folder / Path(claim['path']).name).read_bytes(), claim)
    model = folder / Path(claims[0]['path']).name
    doc, binary = decode_single_buffer(model.read_bytes())
    mesh_nodes = [n for n in doc['nodes'] if 'mesh' in n]
    expected = {'SWIRendo_31_T2/' + name for name in ('bone', 'pulp', 'dentin', 'enamel')}
    require({n.get('name') for n in mesh_nodes} == expected, 'Unexpected FDI31 layers')
    triangles = 0
    for node in mesh_nodes:
        for prim in doc['meshes'][node['mesh']]['primitives']:
            require(prim.get('mode', 4) == 4, 'Expected triangles')
            for i in [prim['indices'], *prim['attributes'].values()]:
                accessor_view(doc, binary, i)
            count = doc['accessors'][prim['indices']]['count']
            require(count % 3 == 0, 'Incomplete triangle indices')
            triangles += count // 3
    require(triangles == 1328980, 'Unexpected retained triangle count')
    return {'glbParsed': True, 'meshLayers': sorted(expected),
            'triangles': triangles, 'imagesHashVerified': 4,
            'scope': 'GLB parse/layout and byte identity only; not rendering or anatomy'}


def verify(raw, output=None):
    require(hashlib.sha256(raw).hexdigest() == EVIDENCE_SHA256, 'FDI31 evidence digest differs')
    evidence = json.loads(raw, object_pairs_hook=unique_keys)
    claims = [claim_for(entry) for entry in evidence['media']]
    if output is not None:
        output = Path(output)
        require(not output.exists() and not output.is_symlink(), 'Output must be a fresh directory')
        require(output.parent.is_dir(), 'Output parent must already exist')
    payloads = []
    with tempfile.TemporaryDirectory(prefix='fdi31-readback-') as cache:
        cache_dir = Path(cache).resolve(strict=True)
        for claim in claims:
            data = download(claim, cache_dir)
            if output is not None:
                payloads.append((Path(claim['path']).name, data))
    consumed = None
    if output is not None:
        output.mkdir()  # Exclusive: never overwrite existing review material.
        try:
            for name, data in payloads:
                with (output / name).open('xb') as target:
                    target.write(data)
            (output / 'README.md').write_text((Path(__file__).with_name('fdi31-source') / 'README.md').read_text())
            consumed = consume(output, claims)
        except Exception:
            shutil.rmtree(output)
            raise
    return {'sourceOnly': True, 'materialized': output is not None, 'consumer': consumed, 'lfsHydrated': False,
            'evidenceSha256': EVIDENCE_SHA256,
            'objects': [{'file': row['path'], 'bytes': row['bytes'], 'sha256': row['sha256']} for row in claims],
            'totalBytes': sum(row['bytes'] for row in claims)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='New directory under an existing parent; never repository media hydration')
    args = parser.parse_args()
    try:
        receipt = verify(EVIDENCE.read_bytes(), args.output)
    except (OSError, ValueError) as error:
        raise SystemExit('STOP: ' + str(error)) from None
    receipt['commit'] = subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    receipt['eventCommit'] = os.environ.get('GITHUB_SHA')
    receipt['runId'] = os.environ.get('GITHUB_RUN_ID')
    encoded = json.dumps(receipt, sort_keys=True, indent=2)
    print(encoded)
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as out:
            out.write('## FDI31 source download: passed\n\n'
                      '5 staged objects verified; no LFS upload/hydration or clinical acceptance.\n\n'
                      '```json\n' + encoded + '\n```\n')


if __name__ == '__main__':
    main()
