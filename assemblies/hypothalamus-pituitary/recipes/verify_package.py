"""Check hydrated package/source/pixel identities; no geometry or runtime claim."""
import hashlib
import json
from pathlib import Path

from assetkit.blobs import read_verified
from assetkit.package_records import record_assets
from assetkit.registry import AssetRegistry, BytePin, ExportRef

PACKAGE = Path(__file__).resolve().parents[1] / 'teaching-stalk-r01'
REVIEW_PATH = Path('reviews/hypothalamus_pituitary/2026-10-29-teaching-stalk-r01')
ROOT = next(parent for parent in PACKAGE.parents if (parent / REVIEW_PATH).is_dir())
REVIEW = ROOT / REVIEW_PATH
EXPECTED = '31ddd537a8aa3ac7dcd75a9a9789132fb10bcfeccb4149e14443d845fd7fb373'


def verify(path, size, sha):
    raw = path.read_bytes()
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f'Identity mismatch or unresolved LFS pointer: {path.relative_to(ROOT)}')


def main():
    build = json.loads((REVIEW / 'build-record.json').read_text())
    artifact = build['artifact']
    if artifact != {'file': 'hypothalamus-pituitary-teaching.glb', 'bytes': 130668, 'sha256': EXPECTED}:
        raise ValueError('Unexpected reviewed candidate identity')
    verify(PACKAGE / artifact['file'], artifact['bytes'], EXPECTED)
    record = PACKAGE.parent / 'asset.record.json'
    version, (asset,) = record_assets(json.loads(record.read_bytes()), record)
    if version == 2:
        registry = AssetRegistry.discover(ROOT)
        inputs = {row['sourceId']: (row['sha256'], row['bytes']) for row in asset['sources']}
        signed = {f'source:bp3d:{role}-source-candidate-01': (row['sha256'], row['bytes'])
                  for role, row in build['sources'].items()}
        if len(inputs) != len(asset['sources']) or inputs != signed:
            raise ValueError('Source pins differ from the retained build evidence')
        for source in asset['sources']:
            ref = ExportRef.from_json(source['ref'], context=source['sourceId'])
            pin = BytePin(source['sha256'], source['bytes'])
            resolved = registry.require_export(ref, expected=pin)
            if resolved.local_path is None:
                raise ValueError(f'Build replay needs a local source for {ref.key}')
            read_verified(ROOT, resolved.local_path.relative_to(ROOT).as_posix(), pin.sha256, pin.bytes)
    else:
        for source in build['sources'].values():
            verify(ROOT / source['file'], source['bytes'], source['sha256'])
    bindings = json.loads((REVIEW / 'renders/raster-bindings.json').read_text())
    expected_names = {f'{version}-{view}.png' for version in ('original', 'updated')
                      for view in ('whole', 'junction', 'junction-side')}
    if len(bindings) != 6 or {b['file'] for b in bindings} != expected_names:
        raise ValueError('Incomplete matched evidence')
    source_shas = {s['sha256'] for s in build['sources'].values()}
    for binding in bindings:
        verify(REVIEW / 'renders' / binding['file'], binding['bytes'], binding['sha256'])
        expected = {EXPECTED} if binding['file'].startswith('updated-') else source_shas
        if {a['sha256'] for a in binding['artifacts']} != expected:
            raise ValueError('Image bound to unexpected model')
    export = json.loads((REVIEW / 'export-check.json').read_text())
    if export['artifact_sha256'] != EXPECTED or any(export[k] for k in
            ('edge_incidence_not_two', 'zero_area_faces', 'nonadjacent_self_contacts')):
        raise ValueError('Export receipt is not passing for this candidate')
    print('PASS: exact candidate, two retained inputs and six bound PNGs; export receipt matches. No runtime claim.')


if __name__ == '__main__':
    main()
