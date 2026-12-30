"""Check authored cases, deterministic image replay and case-reader failure paths."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import shutil
import xml.etree.ElementTree as ET

from assetkit.ultrasound.cases import finding_comparisons, load_cases

ROOT = Path(__file__).resolve().parent


def check_plates(output):
    pins = (ROOT / 'plates.sha256').read_text().splitlines()
    expected = {path: digest for digest, path in (line.split('  ', 1) for line in pins)}
    actual = {path.relative_to(output).as_posix(): path for path in output.rglob('*.svg')}
    original = 'pregnancy/omphalocele-transverse-cutaway.svg'
    if len(expected) != len(pins) or actual.keys() != expected.keys() | {original}:
        raise ValueError('Missing, duplicate or unexpected case plate')
    for name, path in actual.items():
        if name != original and sha256(path.read_bytes()).hexdigest() != expected[name]:
            raise ValueError(f'Changed case plate: {name}')
        if ET.parse(path).getroot().tag != '{http://www.w3.org/2000/svg}svg':
            raise ValueError(f'Invalid SVG: {name}')


def replay(output):
    output.mkdir(parents=True, exist_ok=False)
    for package, build in (
        ('echo', ['node', 'build.mjs']),
        ('vascular', [sys.executable, 'build_cases.py']),
        ('organs', [sys.executable, 'build.py']),
        ('pregnancy', [sys.executable, 'build.py']),
    ):
        folder = ROOT / package
        target = output / package
        subprocess.run([*build, str(target.resolve())], cwd=folder, check=True)
        if (target / 'cases.json').read_bytes() != (folder / 'cases.json').read_bytes():
            raise ValueError(f'Case definitions differ: {package}')
    shutil.copyfile(ROOT / 'vascular/aaa-transverse-cutaway.webp',
                    output / 'vascular/aaa-transverse-cutaway.webp')
    check_plates(output)
    families = load_cases(output)
    finding_comparisons(ROOT, families)
    for cases in families.values():
        for case in cases:
            for view in case['views']:
                for key in ('title', 'caption'):
                    assert view[key].strip(), f"{case['id']}: empty {key}"


def verify_rejections(output):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / 'cases'
        shutil.copytree(output, source)
        plate = source / 'echo/axes.svg'
        original_plate = plate.read_bytes()
        plate.write_bytes(original_plate + b' ')
        try:
            check_plates(source)
        except ValueError as exc:
            assert 'Changed case plate' in str(exc), exc
        else:
            raise AssertionError('A changed case plate passed replay')
        plate.write_bytes(original_plate)
        data = source / 'echo/cases.json'
        original = data.read_text()
        def reject(edit, expected):
            cases = json.loads(original)
            edit(cases)
            data.write_text(json.dumps(cases))
            try:
                load_cases(source)
            except ValueError as exc:
                assert expected in str(exc), exc
            else:
                raise AssertionError(f'Accepted invalid records: {expected}')
        reject(lambda cases: cases.append(cases[0]), 'Invalid case identity')
        reject(lambda cases: cases.pop(), 'Missing case pathway')
        reject(lambda cases: cases[0]['views'][0].update(image='../cases.css'), 'invalid case image')
        reject(lambda cases: cases[0]['views'][0].update(image='missing.svg'), 'invalid case image')
        reject(lambda cases: cases[0].update(sources=[]), 'Missing worked case evidence')
        data.write_text(original)
        cutaway = source / 'vascular/aaa-transverse-cutaway.webp'
        original_cutaway = cutaway.read_bytes()
        cutaway.write_bytes(original_cutaway[:100])
        try:
            load_cases(source)
        except ValueError as exc:
            assert 'Invalid case illustration' in str(exc), exc
        else:
            raise AssertionError('A damaged illustration passed assembly validation')
        cutaway.write_bytes(original_cutaway)
        groups = load_cases(source)
        shutil.copytree(ROOT / 'acquired', source / 'acquired')
        manifest = source / 'acquired/references.json'
        records = json.loads(manifest.read_text())
        record = next(iter(records.values()))
        image = source / 'acquired' / record['path']
        original_image = image.read_bytes()
        image.write_bytes(original_image[:100])
        try:
            finding_comparisons(source, groups)
        except ValueError as exc:
            assert 'image identity' in str(exc), exc
        else:
            raise AssertionError('Truncated acquired source passed assembly validation')
        image.write_bytes(original_image)
        record['afterView'] = 'other-case.svg'
        manifest.write_text(json.dumps(records))
        try:
            finding_comparisons(source, groups)
        except ValueError as exc:
            assert 'no matching case view' in str(exc), exc
        else:
            raise AssertionError('Acquired source could attach to an unrelated view')



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Keep the modeled cases in a fresh directory')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        output = args.output or Path(tmp) / 'cases'
        if output.exists() or output.is_symlink():
            parser.error('Choose a fresh output directory')
        replay(output)
        verify_rejections(output)
    print('Verified all four case families, 147 replayed plates, source illustrations and failure paths.')
