"""Check compact visit authoring and exact expansion through the Worked page writer."""

import json
import sys
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from assetkit import AssetRegistry

REPO = Path(__file__).resolve().parents[1]
STUDY = REPO / 'experiments/ultrasound-sweep'
VISITS = REPO / 'lessons/ultrasound-anatomy/visits'
with patch.object(sys, 'path', [str(STUDY), *sys.path]):
    from exam_sweep import sweep_page
    from worked_slicer import compact, schema


def chapters(visit):
    return visit['record']['workedSlicer']['chapters']


def compact_pose_fields(poses, defaults):
    return [key for key, value in defaults.items() if any(pose[key] != value for pose in poses)]


class CompactVisitTests(unittest.TestCase):
    def resolve(self, authoring):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'visit.json'
            raw = compact.encoded(authoring)
            path.write_bytes(raw)
            expanded, digest = compact.load_visit(path)
            self.assertEqual(digest, sha256(raw).hexdigest())
            return expanded

    def compare_page(self, original, resolved):
        records = sorted({part['ref']['record'] for part in original['record']['workedSlicer']['parts']})
        registry = AssetRegistry.load_records(REPO, records)
        expected, expected_exports = schema.visit_data(original, registry)
        actual, exports = schema.visit_data(resolved, registry)
        self.assertEqual(exports, expected_exports)
        self.assertEqual(
            sweep_page(actual, resolved['owner'], resolved['familyTitle']),
            sweep_page(expected, original['owner'], original['familyTitle']),
        )

    def runtime_fixture(self):
        source = VISITS / 'breast-supplemental-screening/visit.json'
        original, _ = compact.load_visit(source)
        authoring = deepcopy(original)
        authoring['version'] = 2
        for chapter in chapters(authoring):
            poses = chapter.get('poses')
            if poses:
                fields = compact_pose_fields(poses, chapter['pose'])
                table = {'fields': fields, 'rows': [[pose[field] for field in fields] for pose in poses]}
                rewritten = {('poseTimeline' if key == 'poses' else key): (table if key == 'poses' else value)
                             for key, value in chapter.items()}
                chapter.clear()
                chapter.update(rewritten)
        return source, original, authoring

    def test_runtime_compacts_saved_pose_and_expands_exact_page(self):
        _, original, authoring = self.runtime_fixture()
        table = chapters(authoring)[0]['poseTimeline']
        lines = compact.encoded(authoring).decode().splitlines()
        self.assertLessEqual(len(lines), len(json.dumps(original, indent=2).splitlines()) // 4)
        row = json.dumps(table['rows'][0], ensure_ascii=False)
        rows = next(i for i, line in enumerate(lines) if '"rows": [' in line)
        self.assertEqual(lines[rows + 1].strip().removesuffix(','), row)
        self.compare_page(original, self.resolve(authoring))

    def test_ct_table_expands_source_frames_and_paths_exactly(self):
        original, _ = compact.load_visit(VISITS / 'abdomen-survey/visit.json')
        authoring = deepcopy(original)
        authoring['version'] = 2
        chapter = chapters(authoring)[0]
        ct = chapter['ct']
        frames = ct['frames']
        poses = [frame['pose'] for frame in frames]
        fields = compact_pose_fields(poses, chapter['pose'])
        table = {
            'source': 'liver',
            'scan': '../../../sweeps/liver/media/scan-{frame:02d}.webp',
            'overlay': '../../../sweeps/liver/media/section-{frame:02d}.webp',
            'fields': fields,
            'rows': [[frame['frame'], *[pose[field] for field in fields]]
                     for frame, pose in zip(frames, poses, strict=True)],
        }
        chapter['ct'] = {('frameTable' if key == 'frames' else key): (table if key == 'frames' else value)
                         for key, value in ct.items()}
        self.compare_page(original, self.resolve(authoring))

        table['scan'] = '../../../sweeps/liver/media/scan-{frame.__class__}.webp'
        with self.assertRaisesRegex(ValueError, 'one frame placeholder'):
            self.resolve(authoring)

    def test_rejects_ambiguous_or_invalid_compact_pose_rows(self):
        _, _, authoring = self.runtime_fixture()
        chapter = chapters(authoring)[0]
        chapter['poses'] = []
        with self.assertRaisesRegex(ValueError, 'without another timeline'):
            self.resolve(authoring)
        del chapter['poses']

        table = chapter['poseTimeline']
        table['fields'].append(table['fields'][0])
        with self.assertRaisesRegex(ValueError, 'unique saved-pose fields'):
            self.resolve(authoring)
        table['fields'].pop()

        table['rows'][0].append(1)
        with self.assertRaisesRegex(ValueError, 'must match their columns'):
            self.resolve(authoring)

    def test_version_one_passes_through(self):
        _, original, _ = self.runtime_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'visit.json'
            path.write_text(json.dumps(original, indent=2))
            self.assertEqual(compact.load_visit(path), schema.load_visit(path))
