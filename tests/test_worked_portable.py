"""Exercise portable cache reuse, isolation and recovery before a pilot."""

import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'experiments/ultrasound-sweep'),
                                str(ROOT / 'sites/anatomy-gallery/tools'), *sys.path]):
    from worked_slicer import portable, pretrial


class WorkedPortableTests(unittest.TestCase):
    def test_reuses_verified_cache_without_sharing_writes_and_repairs_corruption(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            release = root / 'release'
            release.mkdir()
            data = b'packed route'
            manifest = json.dumps({'version': 1, 'routes': {'/ultrasound-player/study.js': {
                'sha256': sha256(data).hexdigest(), 'bytes': len(data),
            }}}).encode()
            pin = sha256(manifest).hexdigest()
            (release / 'manifest.json').write_bytes(manifest)
            cache = root / 'cache'

            def export(_, __, output):
                (output / portable.PLAYER).mkdir(parents=True)
                (output / portable.PLAYER / 'study.js').write_bytes(data)

            with patch.object(portable, 'export_player', side_effect=export) as export_mock:
                portable.materialize_player(release, pin, root / 'first', cache=cache)
                seed = cache / pin / portable.PLAYER / 'study.js'
                (root / 'first' / portable.PLAYER / 'study.js').write_bytes(b'candidate change')
                self.assertEqual(seed.read_bytes(), data)
                portable.materialize_player(release, pin, root / 'second', cache=cache)
                self.assertEqual(export_mock.call_count, 1)
                seed.write_bytes(b'bad cache')
                portable.materialize_player(release, pin, root / 'recovered', cache=cache)
                self.assertEqual(export_mock.call_count, 2)
                self.assertEqual(seed.read_bytes(), data)
                portable.materialize_player(release, pin, root / 'clean', cache=cache, clean_export=True)
                self.assertEqual(export_mock.call_count, 3)
                with self.assertRaisesRegex(ValueError, 'independent SHA-256'):
                    portable.materialize_player(release, '0' * 64, root / 'wrong', cache=cache)
                self.assertFalse((root / 'wrong').exists())

    def test_pilot_routes_rewrite_only_the_selected_visit_and_its_adapter(self):
        record = {'id': 'aaa-positive'}
        pages = {
            'worked/tours/aaa/aaa-positive.html': b'aaa-positive-sweep.html aaa-negative.html',
            'worked/tours/aaa/aaa-positive-sweep.html': b'aaa-positive.html slicer-aaa-positive.js case-sweep-slicer.js',
            'worked/cases/aaa-positive.html': b'aaa-positive.html?chapter=sac-maximum',
        }
        with patch.object(pretrial, 'render_pages', return_value=pages):
            pilot = pretrial.pilot_pages(Path('.'), {}, record)
        self.assertEqual(pilot, {
            'worked/tours/aaa/wave5c-aaa-positive.html': b'wave5c-aaa-positive-sweep.html aaa-negative.html',
            'worked/tours/aaa/wave5c-aaa-positive-sweep.html': (
                b'wave5c-aaa-positive.html wave5c-slicer-aaa-positive.js wave5c-case-sweep-slicer.js'
            ),
            'worked/cases/wave5c-aaa-positive.html': b'wave5c-aaa-positive.html?chapter=sac-maximum',
        })
