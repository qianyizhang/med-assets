"""Exercise portable cache reuse, isolation and recovery before a pilot."""

import json
import shutil
import struct
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from assetkit.ultrasound.poses import verify_placement

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'experiments/ultrasound-sweep'),
                                str(ROOT / 'sites/anatomy-gallery/tools'), *sys.path]):
    from worked_slicer import portable, pretrial


class WorkedPortableTests(unittest.TestCase):
    def test_pregnancy_placement_preserves_size_position_and_oriented_faces(self):
        vertices = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
        faces = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]

        def write(path, points, triangles):
            path.write_bytes(struct.pack('<2I', len(points), len(triangles)) +
                             b''.join(struct.pack('<3f', *point) for point in points) +
                             b''.join(struct.pack('<3I', *face) for face in triangles))

        frame = SimpleNamespace(convention='authored-sweep', millimetres_per_unit=1.5)
        registry = SimpleNamespace(require_export=lambda _: SimpleNamespace(frame=frame))
        coordinates = {'voxelMm': 1.5, 'rasMmFromVoxel': [
            [1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1],
        ]}
        target = {'id': 'right-ovary', 'file': 'right-ovary.mesh', 'ref': {
            'asset': 'anatomy:authored:pregnancy-early-normal-worked',
            'revision': 'r01', 'export': 'right-ovary',
        }}
        donor = dict(target, ref=dict(target['ref'], export='left-ovary'))
        with TemporaryDirectory() as folder:
            old = Path(folder) / 'old.mesh'
            new = Path(folder) / 'new.mesh'
            write(old, [(x + 52, y, z) for x, y, z in vertices], faces)
            write(new, vertices, [(b, c, a) for a, b, c in reversed(faces)])

            def check(scale=1, offset=52):
                matrix = [[scale, 0, 0, offset], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
                verify_placement(old, new, target, dict(donor, meshToVoxel=matrix),
                                coordinates, registry)

            check()
            with self.assertRaisesRegex(ValueError, 'physical size and handedness'):
                check(scale=1 / 1.5)
            with self.assertRaisesRegex(ValueError, 'physical size and handedness'):
                check(scale=-1)
            with self.assertRaisesRegex(ValueError, 'misses the frozen surface'):
                check(offset=51)
            write(new, vertices, [(a, c, b) for a, b, c in faces])
            with self.assertRaisesRegex(ValueError, 'topology or winding'):
                check()

    def test_echo_overlay_stages_its_pose_import_on_an_older_baseline(self):
        source = ROOT / 'lessons/ultrasound-anatomy/visits/echo-normal'
        pose_route = 'worked/anatomy-pose.js'
        loader = pretrial.runtime_file(ROOT, 'anatomy-pose.js').read_bytes()
        for label, existing in [('absent', None), ('matching', loader), ('conflicting', b'wrong loader')]:
            with self.subTest(baseline=label), TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                player = root / 'baseline'
                (player / 'worked').mkdir(parents=True)
                routes = {}
                if existing is not None:
                    (player / pose_route).write_bytes(existing)
                    routes[pretrial.PREFIX + pose_route] = dict(sha256=sha256(existing).hexdigest(), bytes=len(existing))
                manifest = json.dumps(dict(version=1, routes=routes)).encode()
                (root / 'manifest.json').write_bytes(manifest)
                pin = sha256(manifest).hexdigest()
                visit = json.loads((source / 'visit.json').read_bytes())
                visit.update(baselineManifest=pin, workedReceiptSha256=sha256(pretrial.WORKED_RECEIPT.read_bytes()).hexdigest(), evidence={})
                visit.pop('heldChapters', None)
                (root / 'visit.json').write_text(json.dumps(visit))
                for name in ('acquisition.js', *visit['modules']):
                    shutil.copyfile(source / name, root / name)
                output = root / 'output'
                # Exercise additive module staging without requiring hydrated meshes
                # or the historical review bundle in an offline checkout.
                with (patch.object(pretrial, 'overnight_visit', return_value={}),
                      patch.object(pretrial, 'pilot_pages', return_value={}),
                      patch.object(pretrial, 'mesh_bytes', return_value=b'synthetic mesh payload')):
                    def assemble():
                        return pretrial.assemble(root, pin, [root / 'visit.json'], root, output,
                                                 portable=player, overnight=True, tag='wave5e-')

                    if existing is not None and existing != loader:
                        with self.assertRaisesRegex(ValueError, 'SHA-256'):
                            assemble()
                        self.assertFalse(output.exists())
                        continue
                    receipt = assemble()
                renderer = output / portable.PLAYER / 'worked/cases/echo/wave5e-echo-runtime.js'
                self.assertIn("from '../../anatomy-pose.js'", renderer.read_text())
                self.assertEqual((renderer.parent / '../../anatomy-pose.js').read_bytes(), loader)
                self.assertEqual(pretrial.PREFIX + pose_route in receipt['addedRoutes'], existing is None)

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
