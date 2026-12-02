"""Regression checks for the Wave 5 chapter inventory."""

import csv
import importlib.util
import json
import unittest
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

from assetkit.delivery import Consumer, Pin, Requirement
from assetkit.registry import Asset, CoordinateFrame, Export, Revision

STUDY = Path(__file__).resolve().parents[1] / "experiments/ultrasound-sweep"
spec = importlib.util.spec_from_file_location("chapter_survey", STUDY / "survey_chapter_assets.py")
assert spec and spec.loader
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)


class ChapterSurveyTests(unittest.TestCase):
    def pancreas_quality_inputs(self):
        lock = {survey.PANCREAS_QUALITY_LOCK: survey.PANCREAS_QUALITY_SHA256}
        quality = survey.approved_pancreas_quality_exception(lock)
        scope = survey.PANCREAS_SCOPE
        ref = quality["exportRef"]
        mesh = quality["meshSha256"]
        review = dict(
            source="sweep",
            case=scope[0],
            part=scope[1],
            revision=ref,
            meshSha256=mesh,
            task=quality["task"],
            reviewer="Independent reviewer",
            reviewedOn="2026-12-01",
            rubric="test",
            scores=quality["scores"],
            scoreEvidence=dict.fromkeys(survey.AXES, "Independent evidence"),
        )
        return lock, quality, {scope: (ref, "canonical")}, review

    def test_missing_sweep_part_or_pin_in_delivered_catalog(self):
        expected = json.loads((STUDY / "gallery-discovery/catalog.json").read_bytes())["tours"]
        with TemporaryDirectory() as tmp:
            player = Path(tmp)
            catalog = player / "abdomen-tours.js"

            def write(tours):
                catalog.write_text(f"const abdomenTours = {json.dumps(tours)};\n")

            write(expected)
            self.assertEqual(survey.standalone_sweeps(player), expected)
            missing_part = deepcopy(expected)
            missing_part[0]["parts"].pop()
            missing_pin = deepcopy(expected)
            missing_pin[0]["sceneAssets"].popitem()
            for tours in (expected[1:], missing_part, missing_pin):
                write(tours)
                with self.assertRaisesRegex(ValueError, "standalone sweep catalog differs"):
                    survey.inventory(player)

    def test_structural_section_gap_blocks_only_its_worked_visit(self):
        def row(unit, role, relation):
            return dict(
                surface="worked", unit=unit, chapter="scan", role=role, assetkit_relation=relation
            )

        section = row("abnormal", "section-input", "unmigrated-gap")
        rows = [
            row("normal", "primary-3d", "canonical"),
            row("normal", "section-input", "exception"),
            row("abnormal", "primary-3d", "canonical"),
            section,
            row("comparison-only", "companion", "companion-only"),
        ]
        self.assertEqual(survey.fully_pinned_worked_chapters(rows), 1)
        section["assetkit_relation"] = "variant"
        self.assertEqual(survey.fully_pinned_worked_chapters(rows), 2)

    def test_metadata_rejects_source_catalog_and_protected_pin_drift(self):
        digest = "a" * 64
        ref = "anatomy:test:organ@r01:organ"
        asset = Asset(
            id="anatomy:test:organ",
            title="Organ",
            kind="model",
            owner_dir="models/test",
            source_manifest="models/test/asset.record.json",
        )
        revision = Revision(id="r01")
        export = Export(
            id="organ",
            format="mesh",
            path="models/test/organ.mesh",
            sha256=digest,
            storage_status="pointer-match",
        )
        pin = Pin(
            asset_id=asset.id,
            revision_id=revision.id,
            export_id=export.id,
            requirement_id="part:organ",
            registration="native",
        )
        source = Consumer(
            id="ultrasound:sweep:test:unit",
            title="Test",
            kind="ultrasound-sweep",
            owner_path=f"{survey.STUDY_PATH}/test.json",
            requirements=(
                Requirement(id="part:torso", description="Exterior"),
                Requirement(id="part:organ", description="Test organ"),
            ),
            pins=(pin,),
        )
        tour: dict[str, Any] = dict(
            id="unit",
            region="Region",
            parts=[{"id": "organ"}],
            sceneAssets={
                "organ": {
                    "asset": asset.id,
                    "revision": revision.id,
                    "export": export.id,
                    "registration": "native",
                }
            },
            meshSha256={"torso": "b" * 64, "organ": digest},
            meshPaths={"torso": "geometry/torso.mesh", "organ": "geometry/organ.mesh"},
        )
        lock: dict[str, Any] = {
            "sweeps": {
                "unit": {
                    "track": "test.json",
                    "family": "Region",
                    "slots": {"torso": "gap", "organ": ref},
                }
            },
            "protectedExportDigests": {ref: digest},
        }
        references = {ref: (asset, revision, export)}
        pinned, gaps, proposals = survey.check_sweep_metadata([tour], [source], lock, references)
        self.assertEqual(pinned, {("unit", "organ"): (ref, "canonical")})
        self.assertEqual(gaps, {("unit", "torso")})
        self.assertFalse(proposals)

        scope = CoordinateFrame(convention="voxel-index", sweep="unit", slot="organ")
        scoped = export.model_copy(update={"frame": scope})
        scoped_refs = {ref: (asset, revision, scoped)}
        self.assertEqual(
            survey.check_sweep_metadata([tour], [source], lock, scoped_refs)[0], pinned
        )
        mismatch = scoped.model_copy(update={"frame": scope.model_copy(update={"slot": "other"})})
        with self.assertRaisesRegex(ValueError, "requires the exact slot 'other', got 'organ'"):
            survey.check_sweep_metadata([tour], [source], lock, {ref: (asset, revision, mismatch)})

        for changed, error in (
            ({**tour, "parts": []}, "Standalone slots.*missing"),
            ({**tour, "parts": [*tour["parts"], {"id": "unexpected"}]}, "Standalone slots.*new"),
            ({**tour, "parts": [*tour["parts"], {"id": "organ"}]}, "Duplicate standalone part"),
            ({**tour, "meshSha256": {"organ": digest}}, "Mesh digests.*missing"),
            (
                {**tour, "meshSha256": {**tour["meshSha256"], "organ": "c" * 64}},
                "Protected AssetKit pin regressed",
            ),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                survey.check_sweep_metadata([changed], [source], lock, references)

        for incorrect in (
            source.model_copy(update={"owner_path": "test.json"}),
            source.model_copy(update={"id": "ultrasound:sweep:other:unit"}),
        ):
            with self.assertRaisesRegex(ValueError, "Stale standalone source owner"):
                survey.check_sweep_metadata([tour], [incorrect], lock, references)
        unexpected = deepcopy(lock)
        unexpected["sweeps"]["unit"]["slots"]["organ"] = "gap"
        with self.assertRaisesRegex(ValueError, "Undocumented new AssetKit pin"):
            survey.check_sweep_metadata([tour], [source], unexpected, references)

        changed = source.model_copy(update={"pins": ()})
        with self.assertRaisesRegex(ValueError, "Source and catalog pins"):
            survey.check_sweep_metadata([tour], [changed], lock, references)
        with self.assertRaisesRegex(ValueError, "Protected AssetKit pin regressed"):
            survey.check_sweep_metadata([{**tour, "sceneAssets": {}}], [changed], lock, references)
        wrong = source.model_copy(
            update={"pins": (pin.model_copy(update={"registration": "fitted"}),)}
        )
        with self.assertRaisesRegex(ValueError, "Stale standalone pin or registration"):
            survey.check_sweep_metadata([tour], [wrong], lock, references)

    def test_variant_requires_declared_sources(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "asset.record.json"
            asset = Asset(
                id="anatomy:test:variant",
                title="Variant",
                kind="model",
                owner_dir="models/test",
                source_manifest=path.name,
            )
            revision = Revision(id="r01")
            export = Export(
                id="organ",
                format="mesh",
                variant="pathology",
                path="organ.mesh",
                sha256="a" * 64,
                storage_status="pointer-match",
            )
            with patch.object(survey, "ROOT", root):
                for version in (1, 2):
                    for source_fields in ({}, {"sourceIds": ["missing"]}, {"sourceIds": ["donor"]}):
                        declared = {
                            "assetId": asset.id,
                            "revisions": [
                                {"revisionId": "r00", "sourceIds": ["donor"]},
                                {"revisionId": revision.id, **source_fields},
                            ],
                            "sources": [{"sourceId": "donor"}],
                        }
                        sibling = {
                            "assetId": "anatomy:test:sibling",
                            "revisions": [{"revisionId": revision.id, "sourceIds": ["missing"]}],
                            "sources": [{"sourceId": "missing"}],
                        }
                        package = declared if version == 1 else {"assets": [sibling, declared]}
                        path.write_text(json.dumps({"schemaVersion": version, **package}))
                        with self.subTest(version=version, source_fields=source_fields):
                            if source_fields == {"sourceIds": ["donor"]}:
                                survey.check_export(asset, revision, export, export.sha256, hydrated=False)
                            else:
                                with self.assertRaisesRegex(ValueError, "variant lacks declared revision sourceIds"):
                                    survey.check_export(asset, revision, export, export.sha256, hydrated=False)

    def test_exception_approval_requires_exact_scope_and_reason(self):
        scope = "pregnancy-late-presentation", "fluid_span"
        row = dict(
            surface="sweep",
            unit=scope[0],
            chapter="",
            role="primary-3d",
            part=scope[1],
            category="signal-measurement",
            reason="Depth guide",
            approvedBy="Lead",
            decision="Recorded decision",
        )
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "approvals.json"
            proposals = {scope: "signal-measurement"}
            self.assertEqual(survey.approved_exceptions(None, proposals), {})
            for records, error in (
                ([row], ""),
                ([row, row], "duplicate exception"),
                ([{**row, "part": "amniotic_cavity"}], "Undocumented"),
                ([{**row, "category": "procedural-motion"}], "Undocumented"),
                ([{**row, "chapter": "unapproved"}], "Undocumented"),
                ([{**row, "reason": " "}], "requires exact scope, reason and decision"),
            ):
                path.write_text(json.dumps({"version": 1, "exceptions": records}))
                with self.subTest(error=error):
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            survey.approved_exceptions(path, proposals)
                    else:
                        self.assertEqual(survey.approved_exceptions(path, proposals), {scope: row})

    def test_release_file_membership_and_bytes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            player = root / "ultrasound-player"
            (player / "worked").mkdir(parents=True)
            hashes = {}
            routes = {}
            for name, data in (("abdomen-tours.js", b"tour"), ("worked/view.html", b"view")):
                (player / name).write_bytes(data)
                digest = sha256(data).hexdigest()
                hashes[name] = digest
                routes[f"/ultrasound-player/{name}"] = {"sha256": digest, "bytes": len(data)}
            manifest = root / "manifest.json"
            raw = json.dumps({"version": 1, "routes": routes}).encode()
            manifest.write_bytes(raw)
            digest = sha256(raw).hexdigest()
            worked = {"objects": {hashes["worked/view.html"]: {"bytes": 4, "paths": ["view.html"]}}}
            standalone_sha = survey.fingerprint(
                {"abdomen-tours.js": [hashes["abdomen-tours.js"], 4]}
            )
            self.assertEqual(
                survey.check_release_files(player, manifest, digest, worked, standalone_sha), 2
            )
            # Even a newly sealed manifest cannot silently replace the reviewed renderer or view.
            same_length_change = b"tour".upper()
            changed = deepcopy(routes)
            changed["/ultrasound-player/abdomen-tours.js"]["sha256"] = sha256(
                same_length_change
            ).hexdigest()
            new_manifest = json.dumps({"version": 1, "routes": changed}).encode()
            manifest.write_bytes(new_manifest)
            (player / "abdomen-tours.js").write_bytes(same_length_change)
            with self.assertRaisesRegex(ValueError, "Standalone render inputs differ"):
                survey.check_release_files(
                    player, manifest, sha256(new_manifest).hexdigest(), worked, standalone_sha
                )
            manifest.write_bytes(raw)
            (player / "abdomen-tours.js").write_bytes(b"tour")
            for bad_worked, bad_manifest, error in (
                (worked, "a" * 64, "independently pinned SHA-256"),
                ({"objects": {}}, digest, "Worked player release files.*new"),
                (
                    {"objects": {hashes["worked/view.html"]: {"bytes": 4, "paths": ["view.html", "view.html"]}}},
                    digest,
                    "Duplicate Worked catalog file",
                ),
                (
                    {"objects": {"a" * 64: {"bytes": 4, "paths": ["view.html"]}}},
                    digest,
                    "differs from its worked catalog binding",
                ),
            ):
                with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                    survey.check_release_files(
                        player, manifest, bad_manifest, bad_worked, standalone_sha
                    )
            view = player / "worked/view.html"
            view.write_bytes(b"drift")
            with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
                survey.check_release_files(player, manifest, digest, worked, standalone_sha)
            view.write_bytes(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{hashes['worked/view.html']}\nsize 4\n".encode()
            )
            with self.assertRaisesRegex(ValueError, "Unresolved LFS pointer"):
                survey.check_release_files(player, manifest, digest, worked, standalone_sha)
            view.unlink()
            with self.assertRaisesRegex(ValueError, "Portable player files.*missing"):
                survey.check_release_files(player, manifest, digest, worked, standalone_sha)

    def test_release_inventory_rejects_missing_new_and_stale_rows(self):
        old = dict.fromkeys(survey.FIELDS, "") | dict(
            surface="worked",
            family="Test",
            unit="test",
            chapter="scan",
            part="organ",
            role="primary-3d",
            occurrences="1",
            assetkit_relation="unmigrated-gap",
            target_wave="5B",
        )
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = root / "baseline.csv"
            output = StringIO(newline="")
            writer = csv.DictWriter(output, survey.FIELDS)
            writer.writeheader()
            writer.writerow(old)
            raw = output.getvalue().encode()
            baseline.write_bytes(raw)
            (root / "wave-5-survey.json").write_text(
                json.dumps(dict(csv_sha256=sha256(raw).hexdigest(), csv_bytes=len(raw)))
            )
            with patch.object(survey, "CAMPAIGN", root):
                survey.check_release_rows(baseline, [old], {}, {"changedSweepRows": []})
                for rows, error in (
                    ([], "Release inventory rows.*missing"),
                    ([old, {**old, "part": "new"}], "Release inventory rows.*new"),
                    ([{**old, "occurrences": 2}], "Stale out-of-wave inventory row"),
                ):
                    with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                        survey.check_release_rows(baseline, rows, {}, {"changedSweepRows": []})
                baseline.write_bytes(raw.replace(b"organ", b"clava"))
                with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
                    survey.check_release_rows(baseline, [old], {}, {"changedSweepRows": []})

    def test_release_only_allows_the_exact_reviewed_standalone_row(self):
        old = dict.fromkeys(survey.FIELDS, "") | dict(
            surface="sweep",
            unit="test",
            part="organ",
            role="primary-3d",
            description="Abdomen",
            representation="unbound sweep mesh",
            assetkit_relation="unmigrated-gap",
            rating_status="unrated",
            target_wave="5A",
        )
        changed = old | dict(
            representation="pinned sweep mesh",
            assetkit_ref="a@r01:organ",
            assetkit_relation="canonical",
        )
        records = dict(
            changedSweepRows=[
                dict(
                    unit="test",
                    part="organ",
                    fields={k: v for k, v in changed.items() if old[k] != v},
                )
            ]
        )
        pinned = {("test", "organ"): ("a@r01:organ", "canonical")}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = root / "baseline.csv"
            raw = survey.csv_bytes([old])
            baseline.write_bytes(raw)
            (root / "wave-5-survey.json").write_text(
                json.dumps(dict(csv_sha256=sha256(raw).hexdigest(), csv_bytes=len(raw)))
            )
            with patch.object(survey, "CAMPAIGN", root):
                survey.check_release_rows(baseline, [changed], pinned, records)
                for field, value in (
                    ("title", "Stale"),
                    ("description", "Cardiac"),
                    ("assetkit_relation", "variant"),
                    ("rating_status", "qualified"),
                    ("reason", "prior source"),
                    ("occurrences", "9"),
                ):
                    with self.subTest(field=field), self.assertRaises(ValueError):
                        survey.check_release_rows(
                            baseline, [{**changed, field: value}], pinned, records
                        )
                for mutated in (old | {"description": "Cardiac"}, old | {"assetkit_ref": "wrong"}):
                    with self.assertRaisesRegex(
                        ValueError, "Undocumented standalone inventory change"
                    ):
                        survey.check_release_rows(baseline, [mutated], {}, {"changedSweepRows": []})
                with self.assertRaisesRegex(ValueError, "Missing authorized standalone changes"):
                    survey.check_release_rows(
                        baseline,
                        [old],
                        {},
                        {"changedSweepRows": [dict(unit="other", part="organ", fields={})]},
                    )

    def test_preview_diffs_authorized_rows_against_retained_baseline(self):
        def row(part, surface="sweep"):
            return dict.fromkeys(survey.FIELDS, "") | dict(
                surface=surface,
                family="family",
                unit="unit",
                role="primary-3d",
                part=part,
                rating_status="unrated",
            )

        def index(rows):
            return survey.read_inventory_rows(survey.csv_bytes(rows), "test inventory")

        organ, other, worked = row("organ"), row("other"), row("organ", "worked")
        previous = {**organ, "assetkit_ref": "test@r01:organ"}
        rated = {**previous, "rating_status": "qualified"}
        lock = {
            "sweeps": {
                "unit": {"family": "family", "slots": {"organ": "test@r01:organ", "other": "gap"}}
            },
            "changedSweepRows": [
                dict(unit="unit", part="organ", fields={"assetkit_ref": "test@r01:organ"})
            ],
        }
        baseline = index([organ, other, worked])
        before = index([previous, other, worked])
        scope = {("unit", "organ")}
        self.assertEqual(
            survey.preview_row_changes(
                lock, baseline, before, index([rated, other, worked]), scope
            ),
            (
                [
                    dict(
                        unit="unit",
                        part="organ",
                        fields={"assetkit_ref": "test@r01:organ", "rating_status": "qualified"},
                    )
                ],
                scope,
            ),
        )
        self.assertEqual(
            survey.preview_row_changes(lock, baseline, before, before, set()),
            (lock["changedSweepRows"], set()),
        )
        for candidate, approvals, error in (
            (
                [rated, {**other, "rating_status": "qualified"}, worked],
                scope,
                "Unapproved raw inventory row.*other",
            ),
            (
                [rated, other, {**worked, "rating_status": "qualified"}],
                scope,
                "Unapproved raw inventory row.*worked",
            ),
            (
                [rated, other, worked],
                scope | {("unit", "absent")},
                "Approved scope is not an existing standalone slot",
            ),
            ([other, rated, worked], scope, "Candidate inventory row order differs"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                survey.preview_row_changes(lock, baseline, before, index(candidate), approvals)
        with self.assertRaisesRegex(ValueError, "Duplicate test inventory row"):
            index([rated, rated, worked])

    def test_preview_requires_exact_approval_for_an_effective_only_rating_change(self):
        scope = ("unit", "organ")
        row = dict.fromkeys(survey.FIELDS, "") | dict(
            surface="sweep",
            unit=scope[0],
            part=scope[1],
            role="primary-3d",
            rating_status="qualified",
        )
        previous = {survey.inventory_key(row): row}
        pinned = {scope: ("test@r01:organ", "canonical")}
        lock = {"structuralDecisions": []}
        raw = survey.csv_bytes([row])
        receipt = dict(
            verifiedPortableFiles=1,
            verifiedInventoryRows=1,
            pinned=1,
            structuralGaps=[],
            approvedExceptions=[],
            pinnedUsesNeedingTaskReview=[],
            adjudicatedInventorySha256=sha256(raw).hexdigest(),
            adjudicatedInventoryBytes=len(raw),
        )
        before = survey.previous_release_dispositions(receipt, previous, pinned, lock)
        self.assertEqual(before, {scope: "qualified"})
        pending = [[*scope, "unrated"]]
        candidate = [row.copy()]
        after = survey.apply_release_dispositions(
            candidate, pinned, lock, {**receipt, "pinnedUsesNeedingTaskReview": pending}
        )
        self.assertEqual(after, {scope: "unrated"})
        self.assertEqual(candidate[0]["target_wave"], "5A")
        self.assertEqual(survey.csv_bytes([row]), raw)
        for approvals, error in (
            ({}, "Unapproved effective task disposition change"),
            ({scope: {}}, "Effective-only task disposition changes require exact approval"),
            (
                {scope: {"effectiveRating": {"before": "qualified", "after": "below-target"}}},
                "Effective task disposition differs from its approval",
            ),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                survey.check_preview_dispositions(before, after, approvals, set())
        survey.check_preview_dispositions(
            before,
            after,
            {scope: {"effectiveRating": {"before": "qualified", "after": "unrated"}}},
            set(),
        )
        survey.check_preview_dispositions(before, after, {scope: {}}, {scope})
        with self.assertRaisesRegex(
            ValueError, "Approved inventory or disposition changes: missing"
        ):
            survey.check_preview_dispositions(before, before, {scope: {}}, set())
        with self.assertRaisesRegex(ValueError, "inconsistent pending task dispositions"):
            survey.previous_release_dispositions(
                {**receipt, "pinnedUsesNeedingTaskReview": pending * 2}, previous, pinned, lock
            )
        with self.assertRaisesRegex(ValueError, "previous adjudicated inventory"):
            survey.previous_release_dispositions(
                {**receipt, "pinnedUsesNeedingTaskReview": pending}, previous, pinned, lock
            )

    def test_pancreas_quality_gate_only_accepts_the_protected_current_review(self):
        lock, quality, pinned, review = self.pancreas_quality_inputs()
        export = Export(id="pancreas", format="mesh", path="test.mesh", sha256=review["meshSha256"])
        refs = {review["revision"]: (None, None, export)}
        original = survey.read_json(STUDY / "development/asset-reviews/originals/reviews.json")
        old = next(row for row in original["records"] if row["case"] == row["part"] == "pancreas")
        name = quality["reviewPackage"]
        lock["protectedReviews"] = {}
        receipt = {"below_target_reviews": []}
        declared_identity = survey.declared_identity
        validate_reviews = survey.validate_reviews

        def fixture_identity(root, part):
            if part == survey.RUBRIC_PATH:
                return "a" * 64, 1
            return declared_identity(root, part)

        def fixture_reviews(path, *, allow_lfs_pointers, archives):
            if path.parent.name == "originals":
                # The retained images may be LFS pointers in the offline checkout.
                return survey.read_json(path)
            return validate_reviews(path, allow_lfs_pointers=allow_lfs_pointers)

        with TemporaryDirectory() as tmp, patch.object(survey, "STUDY", Path(tmp)):
            review_root = Path(tmp) / "development/asset-reviews"
            for package, records in (("originals", [old]), (name, [review])):
                path = review_root / package / "reviews.json"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(dict(version=1, rubricHash="a" * 64, records=records)))
                lock["protectedReviews"][package] = sha256(path.read_bytes()).hexdigest()
            path = review_root / name / "reviews.json"
            for records, error in (
                ([review], ""),
                ([], "requires one exact current standalone review"),
                ([{**review, "prior": True}], "differs from the approved standalone review"),
                (
                    [{**review, "case": "kidney-right", "additionalUses": [{"case": "pancreas"}]}],
                    "Pancreas quality exception forbids aliases",
                ),
                (
                    [{**review, "additionalUses": [{"case": "kidney-right"}]}],
                    "Pancreas quality exception forbids aliases",
                ),
                ([{**review, "task": "Trace the contour"}], "approved standalone review"),
                (
                    [{**review, "scores": {**review["scores"], "form": 3}}],
                    "approved standalone review",
                ),
                (
                    [{**review, "scoreEvidence": {**review["scoreEvidence"], "economy": " "}}],
                    "approved standalone review",
                ),
                (
                    [{**review, "case": "another-sweep"}],
                    "requires one exact current standalone review",
                ),
                ([{**review, "revision": review["meshSha256"]}], "approved standalone review"),
                ([{**review, "meshSha256": "0" * 64}], "approved standalone review"),
                (
                    [
                        review,
                        {**review, "revision": "0" * 64, "meshSha256": "0" * 64, "prior": True},
                    ],
                    "requires one exact",
                ),
            ):
                package = dict(version=1, rubricHash="a" * 64, records=records)
                path.write_text(json.dumps(package))
                lock["protectedReviews"][name] = sha256(path.read_bytes()).hexdigest()
                with (
                    self.subTest(error=error, records=records),
                    patch.object(survey, "declared_identity", side_effect=fixture_identity),
                    patch.object(survey, "validate_reviews", side_effect=fixture_reviews),
                    patch.object(survey, "current_chapter_pins", return_value={}),
                    patch.object(survey, "check_export"),
                ):
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            survey.check_review_bindings(
                                {}, receipt, refs, pinned, lock, quality, hydrated=False
                            )
                    else:
                        for hydrated in (False, True):
                            self.assertEqual(
                                survey.check_review_bindings(
                                    {}, receipt, refs, pinned, lock, quality, hydrated=hydrated
                                ),
                                [],
                            )
                        self.assertEqual(
                            survey.check_review_bindings(
                                {}, receipt, refs, pinned, lock, None, hydrated=False
                            ),
                            [[*survey.PANCREAS_SCOPE, "below-target"]],
                        )

    def test_pancreas_quality_inventory_and_preview_keep_raw_scores(self):
        lock, quality, pinned, review = self.pancreas_quality_inputs()
        lock["structuralDecisions"] = []
        scope = survey.PANCREAS_SCOPE
        row = (
            dict.fromkeys(survey.FIELDS, "")
            | quality["scope"]
            | quality["scores"]
            | dict(
                assetkit_ref=review["revision"],
                assetkit_relation="canonical",
                review_id=quality["reviewId"],
                rating_status="below-target",
                target_wave="5A",
            )
        )
        results = dict(
            pinned=1,
            structuralGaps=[],
            pendingExceptions=[],
            approvedExceptions=[],
            approvedQualityExceptions=[quality],
            pinnedUsesNeedingTaskReview=[],
        )
        rows = [row.copy()]
        before = {scope: "unrated"}
        after = survey.apply_release_dispositions(rows, pinned, lock, results)
        self.assertEqual(after, {scope: survey.PANCREAS_QUALITY_DISPOSITION})
        self.assertEqual(rows, [row | {"target_wave": "", "reason": quality["reason"]}])
        self.assertEqual(results["pinnedUsesNeedingTaskReview"], [])
        with self.assertRaisesRegex(ValueError, "requires exact approval"):
            survey.check_preview_dispositions(before, after, {scope: {}}, {scope})
        approval = {scope: {"effectiveRating": {"before": before[scope], "after": after[scope]}}}
        survey.check_preview_dispositions(before, after, approval, {scope})

        effective = survey.csv_bytes(rows)
        previous = survey.read_inventory_rows(survey.csv_bytes([row]), "previous inventory")
        receipt = results | dict(
            verifiedPortableFiles=1,
            verifiedInventoryRows=1,
            adjudicatedInventorySha256=sha256(effective).hexdigest(),
            adjudicatedInventoryBytes=len(effective),
        )
        self.assertEqual(
            survey.previous_release_dispositions(receipt, previous, pinned, lock), after
        )
        with self.assertRaisesRegex(ValueError, "differs from its approved pancreas quality use"):
            survey.previous_release_dispositions(
                receipt | {"approvedQualityExceptions": []}, previous, pinned, lock
            )
        with self.assertRaisesRegex(ValueError, "differs from the raw inventory row"):
            survey.apply_release_dispositions([row | {"form": 3}], pinned, lock, results)

        with (
            patch.object(survey.sys, "argv", ["survey", "gate-metadata", "--require-closed"]),
            patch.object(survey, "metadata_gate", return_value=(None, None, pinned, results)),
            patch.object(survey.sys, "stdout", new_callable=StringIO) as stdout,
        ):
            survey.gate_cli("gate-metadata")
        self.assertEqual(json.loads(stdout.getvalue()), results)

    def test_reviewed_structural_decision_applies_only_to_its_proposed_slot(self):
        old = dict(
            surface="sweep",
            unit="breast",
            part="breast_fat",
            assetkit_relation="exception",
            exception_category="diffuse-interface",
            target_wave="",
        )
        decision = dict(
            unit="breast", part="breast_fat", reason="Primary donor geometry", decision="AGENTS.md"
        )
        lock = {"structuralDecisions": [decision]}
        results = {"structuralGaps": [["breast", "breast_fat"]], "approvedExceptions": []}
        rows = [old.copy()]
        survey.adjudicate_rows(rows, lock, results)
        self.assertEqual(rows[0]["assetkit_relation"], "unmigrated-gap")
        self.assertEqual(rows[0]["target_wave"], "5A")
        self.assertEqual(rows[0]["exception_category"], "")
        with self.assertRaisesRegex(ValueError, "Missing structural decision"):
            survey.adjudicate_rows([old.copy()], {"structuralDecisions": []}, results)
        with self.assertRaisesRegex(ValueError, "Stale structural decision"):
            survey.adjudicate_rows(rows, lock, results)
