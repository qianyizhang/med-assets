"""Join the three reviewed mid-trimester task fragments into one compact visit."""

import argparse
import json
from hashlib import sha256
from math import dist, fsum
from pathlib import Path

from case_library import FAMILIES
from med_assets.artifacts import repo_file, verify_bytes

from .compact import encoded, expand_chapter
from .overlay import WORKED_RECEIPT

GROUPS = ('biometry', 'thorax', 'wall')
BASELINE_WORKED = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1'
COORDINATES = {'voxelMm': 1.5, 'rasMmFromVoxel': [[1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1]]}


def exact_claim(path, bundle):
    raw = path.read_bytes()
    return {'path': path.relative_to(bundle).as_posix(), 'bundle': 'batch',
            'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def unique_update(target, source, label):
    overlap = target.keys() & source.keys()
    if overlap:
        raise ValueError(f'Duplicate {label}: {sorted(overlap)}')
    target.update(source)


def compress_probe(chapter):
    probe = chapter.get('probeTimeline')
    if not probe:
        return chapter
    expanded = expand_chapter(chapter)
    offsets = []
    for crop, physical in zip(expanded['poses'], expanded['probePoses'], strict=True):
        if any(crop[axis] != physical[axis] for axis in ('beam', 'width')):
            return chapter
        beam = crop['beam']
        offset = fsum((p - c) * axis for p, c, axis in zip(physical['contact'], crop['contact'], beam, strict=True))
        reconstructed = [coordinate + offset * axis for coordinate, axis in zip(crop['contact'], beam, strict=True)]
        if dist(reconstructed, physical['contact']) > 1e-7:
            return chapter
        offsets.append(offset)
    compact = dict(chapter)
    del compact['probeTimeline']
    compact['probeOffsetTimeline'] = {'aperture': {key: value for key, value in probe['base'].items()
                                                  if key not in ('contact', 'width', 'beam')},
                                      'offsets': offsets}
    return compact


def report_requirements(kind, chapters):
    eligible = [chapter['id'] for chapter in chapters if chapter.get('requiredParts') or chapter['marks']]
    if kind == 'abnormal':
        decisive = ['insertion', 'omphalocele-sagittal']
    else:
        decisive = eligible
    if not set(decisive) <= set(eligible):
        return None
    return {'chapters': decisive, 'unavailable': 'The impression is unavailable while required registered evidence cannot be verified.'}


def abnormal_display(chapters, parts):
    base = {key for key, part in parts.items()
            if part['ref']['record'] == 'models/pregnancy_mid_ultrasound/asset.record.json'
            and part['ref']['export'] in ('fetus', 'cord')}
    affected = [chapter for chapter in chapters if base.intersection(chapter['parts'])]
    if not affected:
        return
    lesion = ['wall-open-fetus', 'wall-sac-fluid', 'wall-membrane', 'wall-bowel', 'wall-altered-cord']
    if not set(lesion) <= parts.keys():
        raise ValueError('A full abnormal locator needs the same open wall, covered bowel and apical cord as the lesion sections')
    for chapter in affected:
        chapter['displayParts'] = list(dict.fromkeys([key for key in chapter['parts'] if key not in base] + lesion))


def assemble(bundle, kind, output):
    bundle = bundle.resolve(strict=True)
    frozen_path = repo_file(bundle, f'frozen/{kind}.json')
    frozen = json.loads(frozen_path.read_bytes())
    if sha256(WORKED_RECEIPT.read_bytes()).hexdigest() != BASELINE_WORKED:
        raise ValueError('Canonical Worked receipt differs from the protected seal')
    record = frozen['record']
    title, owner, _ = FAMILIES[record['family']]
    if record['id'] != f'pregnancy-mid-{kind}':
        raise ValueError('Expected the selected exact mid-trimester frozen visit')
    original = {track['chapter']['id']: track['chapter'] for track in frozen['tracks']}
    parts, active, held, accuracy, calipers, evidence, shadows = {}, {}, {}, {}, {}, {}, {}
    proposals, fallback = [], []
    for group in GROUPS:
        path = repo_file(bundle, f'{group}/{kind}.json')
        fragment = json.loads(path.read_bytes())
        origin = f'{group}-fragment'
        evidence[origin] = exact_claim(path, bundle)
        for key, claim in fragment.get('evidence', {}).items():
            if key in evidence or not claim['path'].startswith(group + '/'):
                raise ValueError(f'Undeclared fragment evidence: {group}/{key}')
            verify_bytes(repo_file(bundle, claim['path']).read_bytes(), claim)
            evidence[key] = claim
        for part in fragment['parts']:
            if parts.setdefault(part['id'], part) != part:
                raise ValueError(f'Conflicting registered mesh alias: {part["id"]}')
        for chapter in fragment['chapters']:
            key = chapter['id']
            if key in active or key not in original or chapter['evidenceFrame'] != original[key]['evidenceFrame']:
                raise ValueError(f'Unknown, duplicate or displaced saved chapter: {group}/{key}')
            active[key] = chapter
        unique_update(accuracy, fragment['accuracy'], 'authored accuracy')
        unique_update(calipers, fragment.get('calipers', {}), 'caliper claims')
        unique_update(shadows, fragment.get('shadows', {}), 'acoustic window witnesses')
        unique_update(held, {key: {'evidence': origin, **row}
                             for key, row in fragment.get('heldChapters', {}).items()}, 'ordinary holds')
        proposals.extend({'evidence': origin, 'decision': 'proposed', **row}
                         for row in fragment.get('proposedExceptions', []))
        fallback.extend(fragment.get('missingMesh', []))

    if active.keys() & held.keys() or active.keys() | held.keys() != original.keys():
        raise ValueError(f'Every saved chapter must be registered or held: {record["id"]}')
    if active.keys() != accuracy.keys() or any(row.get('pass') is False for row in accuracy.values()):
        raise ValueError(f'Authored cuts must cover every active chapter: {record["id"]}')
    if shadows.keys() != {key for key, row in active.items() if row.get('acousticWindow')}:
        raise ValueError(f'Each active acoustic window needs a browser witness: {record["id"]}')

    chapters = [compress_probe(active[key]) for key in original if key in active]
    if kind == 'abnormal':
        abnormal_display(chapters, parts)
    used = {key for chapter in chapters for field in ('parts', 'displayParts') for key in chapter.get(field, [])}
    if not used <= parts.keys():
        raise ValueError('The timeline names missing mesh aliases')
    pairs = []
    if kind != 'abnormal' and 'kidneys' in active:
        fallback.append({'part': 'wall-kidneys', 'affected': 'kidneys', 'healthy': 'biometry-head'})
    for sample in fallback:
        key, missing = sample['affected'], sample['part']
        if key not in active or missing not in active[key].get('requiredParts', []):
            continue
        healthy = sample.get('healthy')
        if healthy not in active or healthy == key or missing in active[healthy].get('requiredParts', []):
            healthy = next((other for other in active if other != key and missing not in active[other].get('requiredParts', [])), None)
        if healthy:
            pair = {'affected': key, 'healthy': healthy, 'part': missing}
            if pair not in pairs:
                pairs.append(pair)
    if not pairs:
        raise ValueError(f'Provide at least one stable missing-mesh retry: {record["id"]}')

    product = bundle / 'assembled' / kind
    product.mkdir(parents=True, exist_ok=True)
    accuracy_path = product / 'authored-accuracy.json'
    accuracy_path.write_bytes(encoded({'pass': True, 'limitMm': .5, 'chapters': accuracy, 'calipers': calipers}))
    evidence['authored-accuracy'] = exact_claim(accuracy_path, bundle)
    settings = {'accuracy': 'authored-accuracy', 'missingMesh': pairs}
    if shadows:
        shadow_path = product / 'shadow-witness.json'
        shadow_path.write_bytes(encoded({'chapters': shadows}))
        evidence['acoustic-window'] = exact_claim(shadow_path, bundle)
        settings['shadow'] = 'acoustic-window'
    selected_parts = [part for key, part in parts.items() if key in used]
    fields = sorted(set().union(*(part.keys() for part in selected_parts)))
    record['workedSlicer'] = {
        'mediaRoot': f'wave5d-{record["id"]}/', 'coordinates': COORDINATES,
        'runtimeSource': 'pregnancy-mid-authored', 'material': {'mode': 'authored-background'},
        'partTable': {'fields': fields, 'rows': [[part.get(field) for field in fields] for part in selected_parts]},
        'chapters': chapters,
    }
    if requires := report_requirements(kind, chapters):
        record['workedSlicer']['reportRequires'] = requires
    fluid = active.get('fluid')
    if fluid and any(mark.get('clearOf') for mark in fluid['marks']):
        view = next(row for row in record['views'] if row['title'] == 'Document placenta, cervix and fluid')
        view['measurement'] = f"{fluid['measurement']} along the registered line. The ordinary modeled plate records 4.5 cm."
    declaration = {'version': 2, 'owner': owner, 'familyTitle': title, 'standaloneSweep': 'pregnancy-mid',
                   'baselineManifest': frozen['baseline'], 'workedReceiptSha256': BASELINE_WORKED,
                   'record': record, 'media': {}, 'evidence': evidence, 'approvedExceptions': {},
                   'proposedExceptions': proposals, 'heldChapters': held, 'verification': settings}
    raw = encoded(declaration)
    if len(raw) > 250_000 or len(raw.splitlines()) > 2_500:
        raise ValueError(f'The compiled visit exceeds compact limits: {len(raw)} bytes/{len(raw.splitlines())} lines')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('kind', choices=('normal', 'abnormal', 'limited'))
    parser.add_argument('visit', type=Path)
    args = parser.parse_args()
    assemble(args.batch, args.kind, args.visit)


if __name__ == '__main__':
    main()
