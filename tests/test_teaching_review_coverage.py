from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from med_assets.artifacts import declared_identity
from med_assets.derivatives import AssessmentIdentities, DISPLAY_DERIVATIVES
from med_assets.governance import encode_ledger
from med_assets.teaching import (
    ASSESSMENTS, PROMOTION_JOURNAL, REGISTER, SCORECARD, SELECTIONS,
    CurrentTeaching, assessment_digest, render_register, render_scorecard,
)
from med_assets import teaching_promotion
from med_assets.artifacts import install_verified, install_verified_bytes, verify_payload
from teaching_fixture import install_assessments, write_fixture


class TeachingReviewCoverage(unittest.TestCase):
    def test_candidate_collection_verifies_identity_and_preserves_conflicts(self):
        from hashlib import sha256
        from unittest.mock import patch
        from teaching_assessments import collect_candidates
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            recovered = repo / "replay.glb"
            recovered.write_bytes(b"verified teaching geometry")
            digest = sha256(recovered.read_bytes()).hexdigest()
            relative = f".artifacts/teaching-refinements/candidates/{digest}.glb"
            candidate = {"path": relative, "sha256": digest, "bytes": recovered.stat().st_size, "download": True}
            control = {"path": "models/control.glb", "sha256": "a" * 64, "bytes": 1}
            record = SimpleNamespace(row={"export": control, "refinement": {"candidate": candidate}})
            current = SimpleNamespace(gallery=lambda: [record], maintained_exports=lambda: {})
            with patch("teaching_assessments.CurrentTeaching", return_value=current):
                self.assertEqual(collect_candidates(repo, [recovered]), (1, []))
                self.assertEqual(collect_candidates(repo, []), (1, []))
                target = repo / relative
                self.assertEqual(target.read_bytes(), recovered.read_bytes())
                target.write_bytes(b"concurrent change")
                with self.assertRaisesRegex(ValueError, "Existing candidate differs"):
                    collect_candidates(repo, [recovered])
                self.assertEqual(target.read_bytes(), b"concurrent change")

            promoted = {"path": "models/selected.glb", "sha256": digest, "bytes": candidate["bytes"]}
            current.maintained_exports = lambda: {(digest, candidate["bytes"]): promoted["path"]}
            with patch("teaching_assessments.CurrentTeaching", return_value=current):
                self.assertEqual(collect_candidates(repo, []), (0, []))

    def test_current_selection_binds_task_and_review_without_historical_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            (repo / "models").mkdir()
            export, view = "models/control.glb", "models/view.jpg"
            for path, data in ((export, b"test3d"), (view, b"test image")):
                (repo / path).write_bytes(data)
            identities = {}
            for path in (export, view):
                digest, size = declared_identity(repo, path)
                identities[path] = {"path": path, "sha256": digest, "bytes": size}
            row = {"export": identities[export], "task": "Locate the branches.",
                   "axes": [{"score": 3, "observation": "Both branches visible."}] * 4,
                   "sources": [{"path": view, "label": "Inspected view"}], "views": [identities[view]]}
            alternate = {**row, "task": "Explain the parent trunk."}
            install_assessments(repo, [("branches", row), ("trunk", alternate)], selected_task="branches")
            history = repo / "reviews/teaching-assessments/refinement-historical/accepted.json"
            history.parent.mkdir(parents=True)
            history.write_text("An unrelated legacy decision can be unreadable.")
            base = repo / "reviews/fixture/assessment.json"
            owner = json.loads(base.read_text())
            owner["assessments"].extend([{"unused": "Historical control"}] * 2)
            base.write_text(json.dumps(owner))
            current = CurrentTeaching(repo)
            selection, selected = next(current.selected())
            self.assertEqual(selected.row, row)
            self.assertEqual(list(current.gallery()), [selected])
            self.assertEqual(current.resolve(export, "trunk").row, alternate)
            self.assertTrue(render_scorecard(current))

            catalog = json.loads((repo / SELECTIONS).read_text())
            catalog["families"]["fixture-family"]["label"] = "Renamed [family] | *example*"
            (repo / SELECTIONS).write_text(json.dumps(catalog))
            current = CurrentTeaching(repo)
            self.assertEqual(next(current.selected())[0].family_id, selection.family_id)
            register = render_register(current.selections)
            self.assertIn("| Renamed &#91;family&#93; &#124; &#42;example&#42; |", register)
            pin = catalog["collections"][0]["families"][0]["exports"][0]
            pin["taskId"] = "trunk"
            (repo / SELECTIONS).write_text(json.dumps(catalog))
            with self.assertRaisesRegex(ValueError, "Stale maintained assessment pin"):
                render_scorecard(CurrentTeaching(repo))

            pin["taskId"] = "branches"
            (repo / SELECTIONS).write_text(json.dumps(catalog))
            records = json.loads((repo / ASSESSMENTS).read_text())
            records["assessments"][0]["review"] = "reviews/fixture/missing-review.json"
            (repo / ASSESSMENTS).write_text(json.dumps(records))
            with self.assertRaisesRegex(ValueError, "Missing or linked accepted review"):
                render_scorecard(CurrentTeaching(repo))
            del records["assessments"][0]["review"]
            (repo / ASSESSMENTS).write_text(json.dumps(records))
            owner["assessments"][0]["task"] = "A different task."
            base.write_text(json.dumps(owner))
            with self.assertRaisesRegex(ValueError, "Base assessment pin differs"):
                render_scorecard(CurrentTeaching(repo))

            records["assessments"].append(records["assessments"][0])
            (repo / ASSESSMENTS).write_text(json.dumps(records))
            with self.assertRaisesRegex(ValueError, "Duplicate assessment"):
                render_scorecard(CurrentTeaching(repo))

    def test_relocated_checkout_preserves_signed_export_and_source_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            model = "lessons/issued/cutaway.glb"
            model_destination = "lessons/current/cutaway.glb"
            source = "lessons/issued/README.md"
            source_destination = "reviews/fixture/retained/README.md"
            view = "reviews/fixture/portrait.webp"
            claims = {}
            for relative, raw in ((model, b"exact model"), (source, b"source evidence"), (view, b"portrait")):
                path = repo / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                claims[relative] = {"path": relative, "sha256": sha256(raw).hexdigest(), "bytes": len(raw)}
            row = {"export": claims[model], "task": "Trace the opening.",
                   "axes": [{"score": 3, "observation": "Both boundaries visible."}] * 4,
                   "sources": [{"path": source}], "views": [claims[view]]}
            install_assessments(repo, [("opening", row)], selected_task="opening")
            _, original = next(CurrentTeaching(repo).selected())
            ledger = repo / ASSESSMENTS
            catalog = json.loads(ledger.read_bytes())
            catalog["retainedFiles"] = {}
            for relative, destination in ((model, model_destination), (source, source_destination)):
                target = repo / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                (repo / relative).rename(target)
                catalog["retainedFiles"][relative] = {**claims[relative], "path": destination}
            ledger.write_text(encode_ledger(catalog, "assessments"))

            current = CurrentTeaching(repo)
            selection, relocated = next(current.selected())
            self.assertEqual(original, relocated)
            self.assertEqual(selection.checkout_path, model_destination)
            self.assertIn(model_destination, render_register(current.selections))
            (repo / source_destination).write_bytes(b"changed historical evidence")
            with self.assertRaisesRegex(ValueError, "Retained assessment file differs"):
                CurrentTeaching(repo)

    def test_generated_witnesses_bind_source_and_derivative_without_cache(self):
        accepted = "reviews/teaching-assessments/refinement-risk/accepted.json"
        outcomes = json.loads((ROOT / accepted).read_text())["outcomes"]
        recipe = DISPLAY_DERIVATIVES
        bindings = json.loads((ROOT / recipe).read_text())
        for binding in bindings["derivatives"]:
            binding.pop("outputTracked", None)
        witnesses = [item["before"] for item in outcomes
                     if "/display/" in item["before"]["path"] and item["before"]["path"].endswith(".webp")]
        self.assertEqual(len(witnesses), 2)
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary).resolve()
            destination = repo / recipe
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(bindings))
            for claim in witnesses:
                path = claim["path"]
                with self.subTest(witness=path):
                    binding = next(binding for binding in bindings["derivatives"] if binding["output"]["path"] == path)
                    source = binding["source"]["path"]
                    original = repo / source
                    original.parent.mkdir(parents=True, exist_ok=True)
                    digest, size = binding["source"]["sha256"], binding["source"]["bytes"]
                    pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {size}\n"
                    original.write_text(pointer)
                    target = repo / path
                    self.assertFalse(target.exists())
                    identities = AssessmentIdentities(repo)
                    self.assertEqual(identities.check(claim), (claim["sha256"], claim["bytes"]))

                    original.write_text(pointer.replace(digest, "0" * 64))
                    with self.assertRaisesRegex(ValueError, "Display source identity mismatch"):
                        identities.check(claim)
                    original.write_text(pointer)
                    with self.assertRaisesRegex(ValueError, "Identity mismatch"):
                        identities.check({**claim, "sha256": "0" * 64})

                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(b"unused display cache")
                    self.assertEqual(identities.check(claim), (claim["sha256"], claim["bytes"]))
                    wrong = json.loads(json.dumps(bindings))
                    bound = next(binding for binding in wrong["derivatives"] if binding["output"]["path"] == path)
                    bound["source"]["path"] = "wrong-source.png"
                    (repo / "wrong-source.png").write_bytes(b"unrelated source")
                    (repo / recipe).write_text(json.dumps(wrong))
                    with self.assertRaisesRegex(ValueError, "Display source identity mismatch"):
                        AssessmentIdentities(repo).check(claim)
                    (repo / recipe).write_text(json.dumps(bindings))

    def test_tracked_display_requires_current_output_and_validates_historical_claim(self):
        bindings = AssessmentIdentities(ROOT).retained_sources
        binding = next(iter(bindings.values()))
        source, output = binding["source"], binding["output"]
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary).resolve()
            write_fixture(repo, DISPLAY_DERIVATIVES, {"schemaVersion": 1, "derivatives": [binding]})
            identities = AssessmentIdentities(repo)
            target = repo / output["path"]
            target.parent.mkdir(parents=True)
            self.assertFalse((repo / source["path"]).exists())
            with self.assertRaisesRegex(ValueError, "Missing artifact file"):
                identities.check(source)
            digest, size = output["sha256"], output["bytes"]
            target.write_text(f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {size}\n")
            self.assertEqual(identities.check(output), (digest, size))
            self.assertEqual(identities.check(source), (source["sha256"], source["bytes"]))
            with self.assertRaisesRegex(ValueError, "Identity mismatch"):
                identities.check({**source, "sha256": "0" * 64})
            target.write_bytes(b"wrong display")
            with self.assertRaisesRegex(ValueError, "Tracked display identity mismatch"):
                identities.check(source)


class TeachingPromotionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        view = self.claim("reviews/capture.jpg", b"reviewed view")
        self.row = {
            "task": "Trace the visible branch.",
            "export": self.claim("models/control.glb", b"reviewed model"),
            "views": [view],
            "sources": [{"path": view["path"]}],
            "axes": [{"score": 3, "observation": "The branch is visible."}] * 4,
        }
        install_assessments(self.repo, [("trace-branch", self.row)], selected_task="trace-branch")
        self.update_views()

    def claim(self, path, raw):
        output = self.repo / path
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(raw)
        if path.endswith(".glb"):
            record = output.parent / "asset.record.json"
            data = json.loads(record.read_bytes()) if record.exists() else {"schemaVersion":2, "assets":[{
                "assetId":"anatomy:fixture:review","revisions":[{"revisionId":"r01","exports":[]}]}]}
            exports=data["assets"][0]["revisions"][0]["exports"]
            exports[:]=[e for e in exports if e["localPath"]!=output.name]
            exports.append({"id":"main" if output.name=="control.glb" else output.stem,
                            "localPath":output.name,"bytes":len(raw),"sha256":sha256(raw).hexdigest()})
            record.write_text(json.dumps(data))
        return {"path": path, "sha256": sha256(raw).hexdigest(), "bytes": len(raw)}

    def update_views(self):
        current = CurrentTeaching(self.repo)
        (self.repo / REGISTER).write_text(render_register(current.selections))
        scorecard = self.repo / SCORECARD
        scorecard.parent.mkdir(parents=True, exist_ok=True)
        scorecard.write_text(render_scorecard(current))

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "assetkit", "--repo", str(self.repo), "review", *args],
            cwd=self.repo.parent, text=True, capture_output=True, check=False,
        )

    def replacement_review(self):
        row = {**self.row, "export": self.claim("models/replacement.glb", b"replacement model"),
               "route": "library/fixture-family/replacement-r02"}
        row["axes"] = [{"score": 4, "observation": "Both boundaries are sharp."}, *row["axes"][1:]]
        review = "reviews/fixture/owner-review.json"
        batch = {"schemaVersion": 1, "date": "2026-11-23", "evaluator": "Owner", "rubric": {"revision": "fixture"},
                 "assessments": [row]}
        write_fixture(self.repo, review, batch)
        return row, review

    def promotion_args(self, row, review, *, disposition="maintained"):
        args = ["promote", "--review", review, "--reviewed-sha256", assessment_digest(row),
                "--export", row["export"]["path"], "--task-id", "trace-branch",
                "--collection-id", "fixture", "--family-id", "fixture-family", "--disposition", disposition]
        if disposition == "maintained":
            args += ["--replaces", self.row["export"]["path"]]
        return args

    def test_assetkit_review_renders_register_and_rejects_scorecard_drift(self):
        render = self.cli()
        self.assertEqual(render.returncode, 0, render.stderr)
        self.assertEqual(render.stdout, (self.repo / REGISTER).read_text())
        checked = self.cli("check")
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("Validated 1 accepted teaching assessments", checked.stdout)

        (self.repo / SCORECARD).write_text("independent edit\n")
        before = teaching_promotion.read_state(self.repo)
        stale = self.cli("check")
        self.assertEqual(stale.returncode, 1, stale.stderr)
        self.assertEqual(stale.stdout, "")
        self.assertIn("Coverage report drift", stale.stderr)
        self.assertEqual(teaching_promotion.read_state(self.repo), before)

    def test_offline_teaching_command_checks_hidden_task_and_alternative(self):
        hidden = {**self.row, "task": "Inspect both boundaries."}
        alternative = {**self.row, "export": self.claim("models/alternative.glb", b"alternative model")}
        for task, row in (("hidden", hidden), ("alternative", alternative)):
            install_assessments(self.repo, [("trace-branch", self.row), (task, row)], selected_task="trace-branch")
            self.assertEqual(self.cli("check").returncode, 0)
            catalog = json.loads((self.repo / ASSESSMENTS).read_text())
            catalog["assessments"][1]["sha256"] = "b" * 64
            write_fixture(self.repo, ASSESSMENTS, catalog)
            result = self.cli("check")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(f"Accepted assessment pin differs: {row['export']['path']} and task {task}", result.stderr)

        install_assessments(self.repo, [("trace-branch", self.row)], selected_task="trace-branch")
        historical = self.repo / "reviews/older/campaign-assessments.json"
        historical.parent.mkdir()
        historical.write_text("malformed unused historical review")
        self.assertEqual(self.cli("check").returncode, 0)
        third = {**alternative, "task": "Inspect its cross section."}
        install_assessments(self.repo, [("trace-branch", self.row), ("alternative", alternative), ("third", third)],
                            selected_task="trace-branch")
        self.assertIn("Several current tasks without a selected assessment", self.cli("check").stderr)

    def test_promotion_updates_compiled_library_recommendation(self):
        runtime_path = ROOT / "sites/anatomy-gallery/tools/gallery_runtime.py"
        recipe = importlib.util.spec_from_file_location("retained_gallery_runtime", runtime_path)
        runtime = importlib.util.module_from_spec(recipe)
        recipe.loader.exec_module(runtime)
        index = self.repo / "release/delivery-index.json"
        for file in (index, index.with_name("local-delivery.json")):
            write_fixture(self.repo, file.relative_to(self.repo).as_posix(), {"assets": []})
        self.row["route"] = "library/fixture-family/control-r01"
        install_assessments(self.repo, [("trace-branch", self.row)], selected_task="trace-branch")
        self.update_views()

        def compile_candidate():
            campaign = runtime.prepare_campaign_reviews(self.repo, index)
            js = '''
                import { readFileSync } from 'node:fs';
                import { libraryRows } from './sites/anatomy-gallery/app/src/content/gallery/library-compiler.js';
                import { compileLibrary, checkMembership } from './sites/anatomy-gallery/app/src/content/gallery/library-model.js';
                import { decodeLibrary } from './sites/anatomy-gallery/app/src/content/gallery/decode-library.js';
                import { compileResources } from './sites/anatomy-gallery/app/src/content/shared/release-resources.js';

                const reviews = { assessments: [], campaign: JSON.parse(readFileSync(0, 'utf8')) };
                const packages = [{ id: 'fixture-family', label: 'Teaching fixture', media: [] }];
                const selected = libraryRows(reviews, { packages, selected: {} }).filter(row => row.id === 'fixture-family');
                const catalog = compileLibrary(selected, reviews);
                const publicIndex = { assets: [] };
                const resources = compileResources({ publicIndex, reviews,
                  localDelivery: { assets: [], receipts: [] }, archive: [] });
                checkMembership(catalog, publicIndex, resources);
                const { rows: [row] } = decodeLibrary(catalog);
                console.log(JSON.stringify({
                  recommended: row.recommended.library, assessment: row.recommended.assessment,
                  history: row.history.map(revision => revision.library),
                  routes: resources.map(resource => resource.url),
                }));
            '''
            result = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ROOT,
                                    input=json.dumps(campaign), capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        self.assertEqual(compile_candidate()["recommended"], self.row["route"])
        row, review = self.replacement_review()
        row["task"] = "Find both sharp boundaries."
        batch = json.loads((self.repo / review).read_text())
        batch["assessments"] = [row]
        write_fixture(self.repo, review, batch)
        args = self.promotion_args(row, review)
        args[args.index("--task-id") + 1] = "locate-boundaries"
        dry_run = self.cli(*args)
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        applied = self.cli(*args, "--apply", "--expect-state", json.loads(dry_run.stdout)["planSha256"])
        self.assertEqual(applied.returncode, 0, applied.stderr)
        built = compile_candidate()
        self.assertEqual(built["recommended"], row["route"])
        self.assertEqual(built["assessment"]["taskId"], "locate-boundaries")
        self.assertEqual(built["assessment"]["export"], row["export"])
        self.assertEqual(built["assessment"]["axes"][0]["score"], 4)
        self.assertIn(self.row["route"], built["history"])
        for export in (self.row["export"], row["export"]):
            self.assertIn(f"/assets/{export['sha256']}/{Path(export['path']).name}", built["routes"])

    def test_promotion_dry_run_rejects_stale_plan_and_applies_idempotently(self):
        row, review = self.replacement_review()
        args = self.promotion_args(row, review)
        before = teaching_promotion.read_state(self.repo)
        dry_run = self.cli(*args)
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        plan = json.loads(dry_run.stdout)
        self.assertEqual(plan["status"], "dry-run")
        self.assertEqual(plan["disposition"], "maintained")
        self.assertEqual(plan["assessmentAfter"]["axes"][0]["score"], 4)
        self.assertEqual(plan["assessmentAfter"]["route"], "library/fixture-family/replacement-r02")
        self.assertEqual(plan["assessmentAfter"]["evidence"]["views"], self.row["views"])
        self.assertEqual(plan["selectionBefore"][0]["path"], self.row["export"]["path"])
        self.assertEqual(plan["selectionAfter"][0]["path"], row["export"]["path"])
        self.assertEqual(teaching_promotion.read_state(self.repo), before)

        register = json.loads((self.repo / SELECTIONS).read_text())
        register["families"]["fixture-family"]["label"] = "Renamed display label"
        write_fixture(self.repo, SELECTIONS, register)
        stale_state = teaching_promotion.read_state(self.repo)
        for flags in ((), ("--expect-state", plan["planSha256"])):
            rejected = self.cli(*args, "--apply", *flags)
            self.assertEqual(rejected.returncode, 1, rejected.stderr)
            self.assertIn("Promotion plan is stale or missing", rejected.stderr)
            self.assertEqual(teaching_promotion.read_state(self.repo), stale_state)
            self.assertFalse((self.repo / PROMOTION_JOURNAL).exists())
        plan = json.loads(self.cli(*args).stdout)
        self.assertEqual(plan["assessmentAfter"]["taskId"], "trace-branch")

        applied = self.cli(*args, "--apply", "--expect-state", plan["planSha256"])
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(json.loads(applied.stdout)["status"], "applied")
        ledger = (self.repo / ASSESSMENTS).read_text()
        self.assertEqual(ledger, encode_ledger(json.loads(ledger), "assessments"))
        self.assertEqual(self.cli("check").returncode, 0)
        teaching = CurrentTeaching(self.repo)
        self.assertEqual(set(teaching.selections), {"models/replacement.glb"})
        self.assertEqual({record.row["export"]["path"] for record in teaching.gallery()},
                         {"models/control.glb", "models/replacement.glb"})
        repeated = self.cli(*args, "--apply", "--expect-state", plan["planSha256"])
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(json.loads(repeated.stdout)["changedFiles"], [])

    def test_invalid_review_does_not_mutate_and_alternative_keeps_selection(self):
        row, review = self.replacement_review()
        args = self.promotion_args(row, review, disposition="alternative")
        before = teaching_promotion.read_state(self.repo)
        invalid_choice = [*args[:-1], "provisional"]
        self.assertEqual(self.cli(*invalid_choice).returncode, 2)
        wrong = args.copy()
        wrong[wrong.index("--export") + 1] = self.row["export"]["path"]
        self.assertIn("different export", self.cli(*wrong).stderr)
        stale = args.copy()
        stale[stale.index("--reviewed-sha256") + 1] = "e" * 64
        self.assertIn("assessment pin is stale", self.cli(*stale).stderr)
        view = self.repo / self.row["views"][0]["path"]
        raw = view.read_bytes()
        view.unlink()
        self.assertIn("Missing artifact file", self.cli(*args).stderr)
        self.assertEqual(teaching_promotion.read_state(self.repo), before)
        view.write_bytes(raw)

        dry_run = self.cli(*args)
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        plan = json.loads(dry_run.stdout)
        self.assertEqual(plan["changedFiles"], [ASSESSMENTS])
        self.assertEqual(plan["selectionBefore"], plan["selectionAfter"])
        result = self.cli(*args, "--apply", "--expect-state", plan["planSha256"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.cli("check").returncode, 0)

    def test_review_row_discovery_and_new_family(self):
        row, review = self.replacement_review()
        args = self.promotion_args(row, review)
        pin_index = args.index("--reviewed-sha256")
        del args[pin_index:pin_index + 2]
        del args[-2:]
        args[args.index("--family-id") + 1] = "replacement-family"
        args += ["--new-family-label", "Replacement family"]
        dry_run = self.cli(*args)
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        plan = json.loads(dry_run.stdout)
        self.assertEqual(plan["reviewedSha256"], assessment_digest(row))
        self.assertEqual(plan["familyId"], "replacement-family")
        self.assertTrue(plan["galleryMembership"])

        batch = json.loads((self.repo / review).read_text())
        competing = {**row, "decision": "Alternate interpretation of the same task."}
        batch["assessments"].append(competing)
        write_fixture(self.repo, review, batch)
        ambiguous = self.cli(*args)
        self.assertIn("several matching assessments", ambiguous.stderr)
        self.assertIn(assessment_digest(competing), ambiguous.stderr)
        args += ["--reviewed-sha256", assessment_digest(row)]
        pinned = self.cli(*args)
        self.assertEqual(pinned.returncode, 0, pinned.stderr)
        plan = json.loads(pinned.stdout)
        applied = self.cli(*args, "--apply", "--expect-state", plan["planSha256"])
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(self.cli("check").returncode, 0)
        self.assertEqual(json.loads((self.repo / SELECTIONS).read_text())["families"]["replacement-family"],
                         {"label": "Replacement family"})
        args[args.index("--new-family-label") + 1] = "Attempt to rename existing family"
        self.assertIn("distinct stable ID and label", self.cli(*args).stderr)

    def test_interrupted_promotion_recovers_and_refuses_conflicting_edits(self):
        row, review = self.replacement_review()
        promotion = teaching_promotion.Promotion(review, assessment_digest(row), row["export"]["path"],
                                                "trace-branch", "fixture", "fixture-family", "maintained",
                                                self.row["export"]["path"])
        plan = teaching_promotion.promote(self.repo, promotion)
        write_atomic = teaching_promotion.write_atomic

        def interrupt(path, content):
            if path == self.repo / SELECTIONS:
                raise OSError("simulated interruption")
            return write_atomic(path, content)

        with patch.object(teaching_promotion, "write_atomic", side_effect=interrupt):
            with self.assertRaisesRegex(OSError, "simulated interruption"):
                teaching_promotion.promote(self.repo, promotion, apply=True, expect_state=plan["planSha256"])
        self.assertTrue((self.repo / PROMOTION_JOURNAL).is_file())
        pending = self.cli("check")
        self.assertEqual(pending.returncode, 1, pending.stderr)
        self.assertIn("Interrupted teaching promotion", pending.stderr)
        path = self.repo / REGISTER
        original = path.read_text()
        path.write_text("independent edit")
        journal = (self.repo / PROMOTION_JOURNAL).read_bytes()
        conflict = self.cli("recover")
        self.assertEqual(conflict.returncode, 1, conflict.stderr)
        self.assertIn("Teaching promotion conflicts with an edit", conflict.stderr)
        self.assertEqual(path.read_text(), "independent edit")
        self.assertEqual((self.repo / PROMOTION_JOURNAL).read_bytes(), journal)
        path.write_text(original)
        recovered = self.cli("recover")
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertEqual(recovered.stdout, "Recovered teaching promotion.\n")
        self.assertFalse((self.repo / PROMOTION_JOURNAL).exists())
        self.assertEqual(self.cli("check").returncode, 0)
        repeated = self.cli("recover")
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(repeated.stdout, "No teaching promotion to recover.\n")

    def test_verified_install_distinguishes_pointer_conflict_and_exact_replay(self):
        raw = b"known payload"
        claim = self.claim("models/staged.glb", raw)
        staged = self.repo / claim["path"]
        target = self.repo / "models/restored.glb"
        original_paths = set(target.parent.iterdir())
        for install, source in ((install_verified, staged), (install_verified_bytes, raw)):
            with self.subTest(install=install.__name__):
                target.write_text(f"version https://git-lfs.github.com/spec/v1\noid sha256:{claim['sha256']}\nsize {len(raw)}\n")
                self.assertEqual(declared_identity(self.repo, "models/restored.glb"), (claim["sha256"], len(raw)))
                with self.assertRaisesRegex(ValueError, "Unresolved LFS pointer"):
                    verify_payload(target, claim)
                with self.assertRaisesRegex(ValueError, "Unresolved LFS pointer"):
                    install(source, target, claim)
                target.unlink()
                target.symlink_to(staged)
                with self.assertRaisesRegex(ValueError, "Linked artifact path"):
                    install(source, target, claim)
                target.unlink()
                self.assertTrue(install(source, target, claim))
                self.assertFalse(install(source, target, claim))
                self.assertEqual(target.read_bytes(), raw)
                target.unlink()
                self.assertEqual(set(target.parent.iterdir()), original_paths)

    def test_concurrent_apply_serializes_and_reuses_the_result(self):
        row, review = self.replacement_review()
        args = self.promotion_args(row, review)
        plan = json.loads(self.cli(*args).stdout)
        apply = [*args, "--apply", "--expect-state", plan["planSha256"]]
        with ThreadPoolExecutor(max_workers=2) as workers:
            writes = [workers.submit(self.cli, *apply) for _ in range(2)]
        results = []
        for write in writes:
            result = write.result()
            self.assertEqual(result.returncode, 0, result.stderr)
            results.append(json.loads(result.stdout)["status"])
        self.assertCountEqual(results, ["applied", "unchanged"])
        self.assertEqual(self.cli("check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
