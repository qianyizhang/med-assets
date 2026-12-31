"""Retention lookup reports the scoped evidence and names its coverage gaps."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RetentionTest(unittest.TestCase):
    def query(self, *paths):
        return subprocess.run([sys.executable, 'tools/verify.py', 'retained', *paths],
                              cwd=ROOT, capture_output=True, text=True)

    def test_report_follows_named_owners_and_keeps_unknown_paths_unresolved(self):
        item = 'records/work-items/items/TAQ-024-parathyroid-native-form.md'
        status = (ROOT / item).read_text(encoding='utf-8').split('work_status: ', 1)[1].splitlines()[0]
        self.assertIn(status, ('ready', 'wip', 'blocked', 'deferred'))
        result = self.query(
            'models/liver_s1233/exports/r02/liver.mesh',
            'heart/Cardiac_Atlas_Animated/exports/shared-source-r01/cardiac-static-ed.glb',
            'models/bronchial_tree/exports/first-fork-fairing-r15/bronchial-first-fork.glb',
            'models/bronchial_tree/recipes/first-fork-fairing-r15/build.py',
            'reviews/teaching-assessments/reopen-source/parathyroid-extents.webp',
            'experiments/dental-image26/results/films/01-early-decay.mp4',
            'sources/fonts/dejavu/LICENSE.txt',
            'heart/Cardiac_Atlas/exports/anatomy_details.json',
            'heart/Cardiac_Atlas/exports/anatomy_details.json.gz',
            'lessons/one-breath/terminal-airspaces/terminal-airspaces.glb',
            'reviews/teaching-assessments/2026-11-22-respiratory/retained/terminal-airspaces/README.md',
            'unknown/retention-fixture.file',
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('local Git history', result.stdout)
        self.assertNotIn('Recorded v10 Gallery declaration', result.stdout)
        for text in ('models/liver_s1233/exports/r02/liver.mesh\n'
                     '  AssetKit 3D dependency · gallery:candidate:library/anatomy-s1233-liver-window/r02 '
                     '(sites/anatomy-gallery/library-admission.json)\n'
                     '  AssetKit 3D dependency · guides:abdomen-s1233 (reviews/ultrasound/guide-bindings.json)\n'
                     '  AssetKit 3D dependency · ultrasound:case:abdomen-limited-pancreas:ivc-long '
                     '(experiments/ultrasound-sweep/cases/organs/consumer.json)\n'
                     '  AssetKit 3D dependency · ultrasound:case:abdomen-survey:abd-hepatic-vein-doppler '
                     '(experiments/ultrasound-sweep/cases/organs/consumer.json)\n'
                     '  AssetKit 3D dependency · ultrasound:case:abdomen-survey:abd-liver '
                     '(experiments/ultrasound-sweep/cases/organs/consumer.json)\n'
                     '  AssetKit 3D dependency · ultrasound:case:abdomen-survey:ivc-long:pathology '
                     '(experiments/ultrasound-sweep/cases/organs/consumer.json)\n'
                     '  AssetKit 3D dependency · ultrasound:sweep:abdomen-tracks:gallbladder '
                     '(experiments/ultrasound-sweep/abdomen-tracks.json)\n'
                     '  AssetKit 3D dependency · ultrasound:sweep:abdomen-tracks:ivc '
                     '(experiments/ultrasound-sweep/abdomen-tracks.json)\n'
                     '  AssetKit 3D dependency · ultrasound:sweep:abdomen-tracks:liver '
                     '(experiments/ultrasound-sweep/abdomen-tracks.json)\n'
                     '  AssetKit 3D dependency · ultrasound:sweep:abdomen-tracks:portal-vein '
                     '(experiments/ultrasound-sweep/abdomen-tracks.json)\n'
                     '  AssetKit 3D dependency · visit:abdomen-biliary-stone '
                     '(lessons/ultrasound-anatomy/visits/abdomen-biliary-stone/visit.json)',
                     'AssetKit adoption (provisional) · teaching-assessment:heart/Cardiac_Atlas_Animated/'
                     'exports/shared-source-r01/cardiac-static-ed.glb:',
                     'Accepted teaching task bronchial-tree-first-fork',
                     'Maintained selection · Bronchial tree',
                     'Candidate Gallery read declaration /assets/',
                     'Maintained recipe entry point',
                     'reviews/teaching-assessments/reopen-source/parathyroid-extents.webp\n'
                     f'  Open work item ({status}) ({item})',
                     'Declared recovery member · teaching-media',
                     'Private film recovery',
                     'License or attribution record',
                     'Cardiac recovery backing path · heart/Cardiac_Atlas/exports/anatomy_details.json.gz',
                     'Cardiac recovery backing for heart/Cardiac_Atlas/exports/anatomy_details.json',
                     'Accepted teaching task terminal-airspace-study',
                     'Retained assessment file for lessons/one-breath/terminal-study-r02/README.md',
                     'unknown/retention-fixture.file\n  No reference found',
                     'An empty result does not establish that a path can be deleted.'):
            with self.subTest(text=text):
                self.assertIn(text, result.stdout)

    def test_native_package_media_keeps_its_library_reader(self):
        path = 'models/adipose-context/r01/selected-source-pads.glb'
        result = self.query(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('AssetKit 3D dependency · gallery:candidate:library/adipose-context/r01 '
                      '(sites/anatomy-gallery/library-admission.json)', result.stdout)

    def test_indirect_bindings_and_registered_drafts(self):
        targets = {
            'models/molecular/inspection/r01/6ZPO.webp': 'Inspection pair',
            'models/cell_forms/inspection/r01/mitochondrion.webp': 'Inspection pair',
            'models/dental-root-support/v3/media/original-updated.png': 'Package manifest member',
            'reviews/trachea/2026-10-29-open-airway-r06/comparison-whole.svg.br': 'Compressed projection',
            'experiments/ultrasound-sweep/carotid-survey/duplex.js': 'Worked visit module',
            'models/pregnancy_first_normal_worked/exports/spinal-fit-r01/spinal-echoes.mesh': 'Registered draft export',
            'experiments/dental/fdi36-surface-cleanup/evidence/occlusal-detail.png': 'README reference',
            'models/molecular/inspection/r01/missing.webp': 'No reference found',
        }
        result = self.query(*targets)
        self.assertEqual(result.returncode, 0, result.stderr)
        reports = {}
        current = []
        for line in result.stdout.splitlines():
            if line in targets:
                current = reports[line] = []
            elif line.startswith('  '):
                current.append(line)
        for path, reason in targets.items():
            with self.subTest(path=path):
                self.assertIn(reason, '\n'.join(reports[path]))

    def test_path_traversal_is_rejected(self):
        result = self.query('../outside')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('exact repository-relative file path', result.stderr)


if __name__ == '__main__':
    unittest.main()
