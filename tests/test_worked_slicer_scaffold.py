"""Check explicit worked-slicer inputs and the frozen ordinary player boundary."""

import json
import sys
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from assetkit import AssetKitError, AssetRegistry, BytePin, ExportRef
from assetkit.ultrasound.runtime import RUNTIME_PACKAGE, runtime_file
from med_assets.artifacts import POINTER_PREFIX, parse_pointer

REPO = Path(__file__).resolve().parents[1]
STUDY = REPO / 'experiments/ultrasound-sweep'
TOOLS = REPO / 'sites/anatomy-gallery/tools'
with patch.object(sys, 'path', [str(STUDY), str(TOOLS), *sys.path]):
    import ultrasound_worked
    from ultrasound_worked import inputs as worked_inputs
    from ultrasound_worked import prepare_worked
    from worked_slicer import (
        canonical,
        compact,
        overlay,
        pregnancy_runtime,
        schema,
        verify_overlay,
        worked_echo_runtime,
    )

THYROID = REPO / 'lessons/ultrasound-anatomy/visits/thyroid-normal/visit.json'
NODULE = THYROID.parent.parent / 'thyroid-nodule/visit.json'
THYROID_OWNER = Path('models/thyroid_s1127')
THYROID_PIN = BytePin('ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5', 106232)


def identity(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class WorkedSlicerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.declaration, _ = compact.load_visit(THYROID)
        cls.registry = AssetRegistry.discover(REPO)

    def test_combined_catalog_is_checked_directly_against_approved_inputs(self):
        from assetkit.ultrasound import worked_scope as scope

        catalog = json.loads((STUDY / 'gallery-worked/catalog.json').read_bytes())
        decision = json.loads((REPO / scope.COMBINED_DECISION).read_bytes())
        base = json.loads((REPO / scope.CLOSEOUT).read_bytes())
        lock = json.loads((REPO / scope.CAMPAIGN / 'wave-5-metadata.json').read_bytes())

        def check(pin):
            return scope.checked_combined_scope(
                REPO, catalog, self.registry, base, decision, metadata_sha256=pin
            )

        pin = lock['combinedWorkedMetadataSha256']
        approved = check(pin)
        self.assertEqual(sum(len(row['chapters']) for row in approved['visits']), 388)
        self.assertEqual(sum(len(row.get('heldChapters', {})) for row in approved['visits']), 22)
        catalog['visits'][0]['route'] += '?other'
        with self.assertRaisesRegex(ValueError, 'approved combined Worked metadata'):
            check(pin)
        catalog['visits'][0]['route'] = catalog['visits'][0]['route'].removesuffix('?other')
        # A changed catalog pin alone cannot override a signed frame.
        approved['visits'][-1]['chapters'][0]['frame'] += 1
        with self.assertRaisesRegex(ValueError, 'exact approved visits'):
            check(scope.metadata_digest(catalog))

    def test_gallery_restore_rejects_a_worked_file_outside_the_catalog(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            package = repo / 'package'
            package.mkdir()
            archives = {}
            for name in ultrasound_worked.ARCHIVES:
                with ZipFile(package / name, 'w'):
                    pass
                archives[name] = identity((package / name).read_bytes())
            catalog = package / 'catalog.json'
            catalog.write_text('{"objects":{},"visits":[]}')
            (package / 'receipt.json').write_text(json.dumps({
                'version': 1, 'inputs': {}, 'catalog': identity(catalog.read_bytes()), 'archives': archives,
            }))
            index, visits = repo / 'routes.json', repo / 'visits.json'
            route = '/ultrasound-player/worked/undeclared.html'
            initial = json.dumps({route: identity(b'undeclared')}).encode()
            index.write_bytes(initial)
            with self.assertRaisesRegex(ValueError, r'Worked player release files.*new.*worked/undeclared\.html'):
                prepare_worked(repo, repo / 'player', index, visits, package=package)
            self.assertEqual(index.read_bytes(), initial)
            self.assertFalse(visits.exists())

    def test_gallery_restore_rejects_a_modified_worked_contract(self):
        receipt = STUDY / 'gallery-worked/receipt.json'
        sealed = json.loads(receipt.read_bytes())
        decision = json.loads((REPO / sealed['closeoutDecision']).read_bytes())
        sources = sealed['inputs'].keys() | set(decision['recipeInputs'])
        sources.add(receipt.relative_to(REPO).as_posix())
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            package = repo / receipt.parent.relative_to(REPO)
            for relative in sources:
                path = repo / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((REPO / relative).read_bytes())
            self.assertEqual(worked_inputs(repo), sealed['inputs'])

            standalone = repo / 'player'
            index, visits = repo / 'routes.json', repo / 'visits.json'
            for relative in (
                'src/med_assets/ultrasound/review.py',
                f'{RUNTIME_PACKAGE}/tours/case-evidence.mjs',
                'models/cardiac_echo_valves/flow-corridor.mjs',
                'experiments/ultrasound-sweep/worked_slicer/standalone_echo/registered-measurements.js',
                'models/cardiac_echo_chest/ports.json',
            ):
                with self.subTest(input=relative):
                    path = repo / relative
                    raw = path.read_bytes()
                    path.write_bytes(raw + b'\n')
                    with self.assertRaisesRegex(ValueError, 'Worked-exam inputs changed'):
                        prepare_worked(repo, standalone, index, visits, package=package)
                    self.assertFalse(standalone.exists())
                    self.assertFalse(visits.exists())
                    path.write_bytes(raw)

            for relative, expected in (
                (THYROID.relative_to(REPO), 'Authored Worked declarations: missing'),
                (THYROID.with_name('acquisition.js').relative_to(REPO), 'Missing artifact file'),
                (Path(RUNTIME_PACKAGE) / 'mesh-bmode.js', 'Worked-exam inputs changed'),
                (Path('experiments/ultrasound-sweep/worked_slicer/pretrial_visits/aaa-positive/acquisition.js'),
                 'Missing artifact file'),
            ):
                with self.subTest(missing=relative):
                    path = repo / relative
                    raw = path.read_bytes()
                    path.unlink()
                    with self.assertRaisesRegex(ValueError, expected):
                        prepare_worked(repo, standalone, index, visits, package=package)
                    self.assertFalse(standalone.exists())
                    self.assertFalse(visits.exists())
                    path.write_bytes(raw)

    def test_thyroid_declaration_matches_frozen_inputs(self):
        record, exports = schema.visit_data(self.declaration, self.registry)
        self.assertEqual(len(exports), 11)
        self.assertEqual([c['acquisition'] for c in record['workedSlicer']['chapters']],
                         ['ct-raster'] * 3 + ['runtime-slicer'] * 3)
        self.assertEqual({c['evidenceFrame'] for c in record['workedSlicer']['chapters']}, {12})
        raw = overlay.WORKED_RECEIPT.read_bytes()
        closeout = json.loads((REPO / 'records/campaigns/ultrasound-refinement/wave-5b/closeout.json').read_bytes())
        combined = json.loads((REPO / json.loads(raw)['closeoutDecision']).read_bytes())
        self.assertEqual(closeout['baselineWorkedReceiptSha256'], self.declaration['workedReceiptSha256'])
        self.assertEqual(combined['compactedPredecessorVisitSha256']['thyroid-normal'], sha256(THYROID.read_bytes()).hexdigest())
        self.assertEqual(overlay.worked_inputs(REPO), json.loads(raw)['inputs'])

    def test_pregnancy_and_echo_staging_use_the_shared_runtime_package(self):
        first = pregnancy_runtime.modules('pregnancy-first')
        late = pregnancy_runtime.modules('pregnancy-late')
        echo = worked_echo_runtime.modules()
        for files, route, name in (
            (first, 'wave5d-pregnancy-scan.js', 'pregnancy-scan.js'),
            (first, 'wave5d-first-nuchal.js', 'pregnancy-nuchal.js'),
            (late, 'wave5d-mid-biometry.js', 'pregnancy-biometry.js'),
            (late, 'wave5d-late-growth.js', 'late-growth.js'),
            (late, 'wave5d-late-ua.js', 'late-ua.js'),
            (echo, 'wave5e-echo-phase.js', 'echo-phase.js'),
            (echo, 'wave5e-echo-flow.js', 'echo-flow.js'),
            (echo, 'wave5e-echo-runtime.js', 'worked-echo.js'),
        ):
            with self.subTest(route=route):
                self.assertEqual(files[route], runtime_file(REPO, f'worked_slicer/{name}').read_bytes())
        self.assertIn(b"from '../../mesh-slicer.js';", echo['wave5e-echo-frame.js'])

    def test_moved_thyroid_package_replays_the_real_worked_binding(self):
        declaration, _ = compact.load_visit(NODULE)
        parts = declaration['record']['workedSlicer']['parts']
        thyroid = next(part for part in parts if part['id'] == 'thyroid')
        ref = ExportRef.from_json(thyroid['ref'], context='thyroid-nodule')
        before = AssetRegistry.discover(REPO).require_export(ref, expected=THYROID_PIN)
        self.assertIsNotNone(before.local_path)
        self.assertEqual(thyroid['file'], 'thyroid.mesh')
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            initial = repo / THYROID_OWNER
            initial.parent.mkdir()
            copytree(REPO / THYROID_OWNER, initial)
            from assetkit.discovery import manifests

            for record in manifests(REPO, 'asset.record.json'):
                target = repo / record.relative_to(REPO)
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(record, target)
            moved = repo / 'packages/neck/thyroid_s1127'
            moved.parent.mkdir(parents=True)
            initial.rename(moved)
            self.assertFalse(initial.exists())

            registry = schema.part_registry(repo, parts)
            record, paths = schema.visit_data(declaration, registry)
            after = registry.require_export(ref, expected=THYROID_PIN)
            self.assertEqual(paths['thyroid'], moved / 'exports/r04/thyroid_gland.mesh')
            self.assertEqual(before.voxel_grid, after.voxel_grid)
            self.assertEqual(before.frame, after.frame)
            self.assertEqual(after.frame.evidence, 'README.md')
            self.assertTrue((moved / after.frame.evidence).is_file())
            self.assertEqual(record['workedSlicer']['coordinates'],
                             declaration['record']['workedSlicer']['coordinates'])
            self.assertEqual(next(p for p in record['workedSlicer']['parts'] if p['id'] == 'thyroid'), thyroid)

            original = before.local_path.read_bytes()
            if original.startswith(POINTER_PREFIX):
                self.assertEqual(parse_pointer(original), (THYROID_PIN.sha256, THYROID_PIN.bytes))
                self.assertEqual(paths['thyroid'].read_bytes(), original)
                with self.assertRaisesRegex(AssetKitError, 'needs LFS hydration'):
                    schema.mesh_bytes(REPO, thyroid, before.local_path)
                with self.assertRaisesRegex(AssetKitError, 'needs LFS hydration'):
                    schema.mesh_bytes(repo, thyroid, paths['thyroid'])
            else:
                raw = schema.mesh_bytes(repo, thyroid, paths['thyroid'])
                self.assertEqual(raw, schema.mesh_bytes(REPO, thyroid, before.local_path))
                self.assertEqual(identity(raw), {'bytes': THYROID_PIN.bytes, 'sha256': THYROID_PIN.sha256})

    def test_thyroid_binding_refuses_legacy_field_and_bad_placement(self):
        declaration, _ = compact.load_visit(NODULE)
        config = declaration['record']['workedSlicer']
        thyroid = next(part for part in config['parts'] if part['id'] == 'thyroid')
        registry = schema.part_registry(REPO, config['parts'])
        for ref in ('anatomy:s1127:thyroid@r04:thyroid',
                    thyroid['ref'] | {'record': 'models/thyroid_s1127/asset.record.json'}):
            broken = deepcopy(declaration)
            broken['record']['workedSlicer']['parts'][0]['ref'] = ref
            with self.assertRaisesRegex(ValueError, 'Invalid export reference'):
                schema.visit_data(broken, registry)
        broken = deepcopy(declaration)
        broken['record']['workedSlicer']['parts'][0]['meshToVoxel'] = [
            [1, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1],
        ]
        with self.assertRaisesRegex(ValueError, 'Incompatible voxel placement'):
            schema.visit_data(broken, registry)
        with TemporaryDirectory() as directory:
            repo = Path(directory)
            owner = json.loads((REPO / THYROID_OWNER / 'asset.record.json').read_bytes())
            revision = next(row for row in owner['assets'][0]['revisions'] if row['revisionId'] == 'r04')
            revision['exports'][0]['voxelGrid']['case'] = 's1233'
            (repo / 'asset.record.json').write_text(json.dumps(owner))
            with self.assertRaisesRegex(ValueError, 'Incompatible voxel placement'):
                schema.visit_data(declaration, AssetRegistry.discover(repo))
        config['coordinates']['rasMmFromVoxel'][0][3] += 1
        with self.assertRaisesRegex(ValueError, 'Incompatible voxel placement'):
            schema.visit_data(declaration, registry)

    def test_thyroid_pointer_resolves_metadata_but_cannot_play(self):
        declaration, _ = compact.load_visit(NODULE)
        config = declaration['record']['workedSlicer']
        thyroid = next(part for part in config['parts'] if part['id'] == 'thyroid')
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            copytree(REPO / THYROID_OWNER, repo / 'thyroid')
            resolved = AssetRegistry.discover(repo).require_export(
                ExportRef.from_json(thyroid['ref'], context='thyroid-nodule'), expected=THYROID_PIN,
            )
            resolved.local_path.write_text(
                'version https://git-lfs.github.com/spec/v1\n'
                f'oid sha256:{THYROID_PIN.sha256}\nsize {THYROID_PIN.bytes}\n'
            )
            registry = AssetRegistry.discover(repo)
            path = schema.binding_path(registry, thyroid, config['coordinates'],
                                       visit='thyroid-nodule', sweep=declaration['standaloneSweep'])
            with self.assertRaisesRegex(ValueError, 'needs LFS hydration'):
                schema.mesh_bytes(repo, thyroid, path)

    def test_compacted_wave_5b_source_checks_membership_and_exact_bytes(self):
        historical = {'thyroid-normal': '0' * 64}
        raw = THYROID.read_bytes()
        current = {'thyroid-normal': sha256(raw).hexdigest()}
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            source = repo / THYROID.relative_to(REPO)
            source.parent.mkdir(parents=True)
            source.write_bytes(raw)
            self.assertEqual(canonical.wave_5b_declarations(repo, historical, compacted=current),
                             {'thyroid-normal': self.declaration})
            with self.assertRaisesRegex(ValueError, 'cover the exact approved visits'):
                canonical.wave_5b_declarations(repo, historical, compacted={})
            source.write_bytes(raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'Accepted Worked declaration changed: thyroid-normal'):
                canonical.wave_5b_declarations(repo, historical, compacted=current)

    def test_canonical_replay_requires_reviewed_decision_before_output(self):
        from contextlib import redirect_stderr
        from io import StringIO

        with TemporaryDirectory() as directory:
            output = Path(directory) / 'new-directory' / 'package'
            for extra in ([], ['--decision', 'decision.json'], ['--review', 'review.json'],
                          ['--decision', 'decision.json', '--review', 'review.json',
                           '--legacy-wave-5b-package', 'old']):
                args = ['canonical', 'overlay', 'release', 'predecessor', str(output), *extra]
                with patch.object(sys, 'argv', args), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                    canonical.main()
                self.assertEqual(error.exception.code, 2)
                self.assertFalse(output.parent.exists())

    def test_refuses_invalid_mesh_roles_refs_digests_and_exceptions(self):
        def pose_only(config):
            config['chapters'][0]['marks'][0]['part'] = 'torso'

        def unknown(config):
            config['parts'][0]['ref']['export'] = 'missing'

        def digest(config):
            config['parts'][0]['sha256'] = '0' * 64

        def exception(config):
            config['chapters'][0]['exceptions'].append('unapproved')

        for edit, message in [(pose_only, 'pose-only shell'), (unknown, 'Unknown declared export'),
                              (digest, 'Conflicting byte pin'), (exception, 'Undeclared chapter exception')]:
            with self.subTest(edit=edit.__name__), self.assertRaisesRegex(ValueError, message):
                trial = deepcopy(self.declaration)
                edit(trial['record']['workedSlicer'])
                schema.visit_data(trial, self.registry)

    def fixture(self, root):
        release, portable, bundle = (root / name for name in ('release', 'portable', 'bundle'))
        for path in (release, portable, bundle):
            path.mkdir()
        declaration = deepcopy(self.declaration)
        record = declaration['record']
        config = record['workedSlicer']
        record['views'] = []
        config['parts'] = [config['parts'][0]]
        config['chapters'] = [dict(config['chapters'][4], exceptions=[])]
        material = b'synthetic acoustic sample'
        local = bundle / 'sample.raw'
        local.write_bytes(material)
        config['material'] = dict(file='sample.raw', **identity(material))
        declaration['media'] = {'sample.raw': dict(path='sample.raw', **identity(material))}
        declaration['approvedExceptions'] = {}
        declaration['evidence'] = {}
        replacements = overlay.selected_pages(record['id'], record['family'])
        control = 'worked/tours/control.html'
        files = {path: b'ordinary Worked route' for path in replacements | {control}}
        for name, content in files.items():
            path = portable / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        routes = {overlay.PREFIX + name: identity(content) for name, content in files.items()}
        raw = overlay.encoded({'version': 1, 'routes': routes})
        (release / 'manifest.json').write_bytes(raw)
        declaration['baselineManifest'] = sha256(raw).hexdigest()
        declaration['workedReceiptSha256'] = sha256(overlay.WORKED_RECEIPT.read_bytes()).hexdigest()
        visit = root / 'visit.json'
        visit.write_bytes(overlay.encoded(declaration))
        (root / 'acquisition.js').write_text('export {};')
        pages = {name: b'opt-in Worked route' for name in replacements}
        return declaration, release, portable, bundle, visit, pages, control

    def test_portable_overlay_isolated_from_control_routes_and_fails_on_drift(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            data, release, portable, bundle, visit, pages, control = self.fixture(root)
            result = root / 'assembled'
            with patch.object(overlay, 'render_pages', return_value=pages), patch.object(
                overlay, 'mesh_bytes', return_value=b'synthetic geometry',
            ):
                receipt = overlay.assemble(release, data['baselineManifest'], [visit], bundle, result, portable=portable)
                self.assertEqual(receipt['unchangedRoutes'], 1)
                player = result / 'ultrasound-player'
                self.assertEqual((player / control).read_bytes(), (portable / control).read_bytes())
                for source, route in (
                    ('mesh-slicer.js', 'worked/mesh-slicer.js'),
                    ('mesh-bmode.js', 'worked/mesh-bmode.js'),
                    ('worked_slicer/case-sweep-slicer.js', 'worked/tours/case-sweep-slicer.js'),
                    ('worked_slicer/case-sweep-slicer.css', 'worked/tours/case-sweep-slicer.css'),
                    ('worked_slicer/worked-slicer-report.js', 'worked/tours/worked-slicer-report.js'),
                    ('worked_slicer/slicer-registered.js', 'worked/cases/organs/slicer-registered.js'),
                ):
                    self.assertEqual((player / route).read_bytes(), runtime_file(REPO, source).read_bytes())
                for page in pages:
                    self.assertEqual((player / page).read_bytes(), pages[page])
                    self.assertEqual((portable / page).read_bytes(), b'ordinary Worked route')
                (portable / control).write_bytes(b'tampered ordinary route')
                with self.assertRaisesRegex(ValueError, 'differs from its recorded'):
                    overlay.assemble(release, data['baselineManifest'], [visit], bundle, root / 'failed', portable=portable)
            self.assertFalse((root / 'failed').exists())

    def test_missing_mesh_or_bundle_and_bad_media_fail_before_publication(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            data, release, portable, bundle, visit, _, _ = self.fixture(root)
            result = root / 'failed'

            def assemble(source):
                return overlay.assemble(release, data['baselineManifest'], [visit], source, result, portable=portable)

            with self.assertRaisesRegex(ValueError, 'Missing local trial input bundle'):
                assemble(root / 'missing')
            with (patch.object(overlay, 'mesh_bytes',
                               side_effect=lambda _, part, name: schema.mesh_bytes(root, part, Path(name).relative_to(REPO))),
                  self.assertRaisesRegex(ValueError, 'Missing export bytes')):
                assemble(bundle)
            (bundle / 'sample.raw').write_bytes(b'bad input')
            with self.assertRaisesRegex(ValueError, 'recorded size or SHA-256'):
                assemble(bundle)
            self.assertFalse(result.exists())

    def test_two_declarations_share_the_renderer_without_overlapping_visits(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            one, release, portable, bundle, first, _, _ = self.fixture(root)
            two = deepcopy(one)
            two['record']['id'] = 'second-visit'
            second = root / 'second' / 'visit.json'
            second.parent.mkdir()
            (second.parent / 'acquisition.js').write_text('export {};')
            raw_manifest = release / 'manifest.json'
            document = json.loads(raw_manifest.read_bytes())
            for page in overlay.selected_pages('second-visit', two['record']['family']):
                bytes_ = b'ordinary second page'
                (portable / page).write_bytes(bytes_)
                document['routes'][overlay.PREFIX + page] = identity(bytes_)
            raw_manifest.write_bytes(overlay.encoded(document))
            digest = sha256(raw_manifest.read_bytes()).hexdigest()
            for path, value in [(first, one), (second, two)]:
                path.write_bytes(overlay.encoded(dict(value, baselineManifest=digest)))

            def render(_, declaration, record):
                return {page: b'opt-in page' for page in overlay.selected_pages(record['id'], record['family'])}

            with patch.object(overlay, 'render_pages', side_effect=render), patch.object(
                overlay, 'mesh_bytes', return_value=b'synthetic geometry',
            ):
                receipt = overlay.assemble(release, digest, [first, second], bundle, root / 'two', portable=portable)
                conflict = b'different bytes for the same served route'
                (bundle / 'conflict.raw').write_bytes(conflict)
                two['baselineManifest'] = digest
                two['media']['sample.raw'] = dict(path='conflict.raw', **identity(conflict))
                two['record']['workedSlicer']['material'] = dict(file='sample.raw', **identity(conflict))
                second.write_bytes(overlay.encoded(two))
                with self.assertRaisesRegex(ValueError, 'Conflicting shared overlay payload: .*sample.raw'):
                    overlay.assemble(release, digest, [first, second], bundle, root / 'failed', portable=portable)
            self.assertEqual(len(receipt['replacedRoutes']), 6)
            self.assertEqual({visit['id'] for visit in receipt['visits']}, {'thyroid-normal', 'second-visit'})
            self.assertEqual(receipt['addedRoutes'].count(overlay.PREFIX + 'worked/tours/case-sweep-slicer.js'), 1)
            self.assertEqual(receipt['addedRoutes'].count(overlay.PREFIX + 'worked/cases/organs/thyroid-pilot/sample.raw'), 1)
            self.assertFalse((root / 'failed').exists())

    def test_verify_overlay_resolves_multi_token_families_and_optional_accuracy(self):
        families = verify_overlay.control_families(REPO)
        self.assertEqual(families['thyroid-normal'], 'thyroid')
        self.assertEqual(families['pregnancy-early-normal'], 'pregnancy-early')
        self.assertEqual(families['pregnancy-late-limited'], 'pregnancy-late')
        with TemporaryDirectory() as tmp:
            proof = Path(tmp)
            with self.assertRaisesRegex(ValueError, 'Missing native accuracy receipt'):
                verify_overlay.visit_accuracy(proof)
            ct = b'{"pass":true}'
            (proof / 'ct-accuracy.json').write_bytes(ct)
            self.assertEqual(verify_overlay.visit_accuracy(proof), {'ctAccuracy': sha256(ct).hexdigest()})

    def test_reused_accuracy_keeps_nodule_additions_local_to_the_new_chapter(self):
        visit = deepcopy(self.declaration)
        chapter = visit['record']['workedSlicer']['chapters'][0]
        chapter['referenceChapter'] = chapter['id']
        chapter['id'] = 'nodule-survey'
        reference = {chapter['referenceChapter']: {'sections': {'thyroid': {'status': 'section'}}, 'calipers': {}}}
        reused = verify_overlay.reused_cuts(visit, self.declaration, reference)
        reused[chapter['id']]['sections']['worked-nodule'] = {'status': 'empty'}
        self.assertEqual(set(reference[chapter['referenceChapter']]['sections']), {'thyroid'})
