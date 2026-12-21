"""Isolated controls only. No review is issued by these tests."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.ultrasound.qualification import review
from med_assets.ultrasound.qualification.decisions import (
    G8,
    effective,
    packet,
    qualified,
    record,
    replay,
)
from med_assets.ultrasound.qualification.ledger import digest

HUMAN = dict(kind="human", id="maintainer", name="Fixture maintainer")
LIN = dict(kind="agent", id="lin", name="Reviewer")
SAM = dict(kind="agent", id="sam", name="Reviewer")
PROOFS = {f"G{i}": "PASS" for i in range(1, 8)}


def choice(version, actor=LIN, outcome="accept", **updates):
    evidence = {key: digest(key) for key in G8}
    evidence["proofs"] = digest(PROOFS)
    row = dict(
        id=f"fixture-{version}",
        version=version,
        policy=1,
        at="2026-12-14T00:00:00+00:00",
        source="form",
        claim="fixture only",
        gate="G8",
        question="Accept the control?",
        evidence=evidence,
        options=[
            "accept",
            "reject",
            "defer",
            "changes",
            "reverse",
            "reopen",
            "preference",
            "investigate",
        ],
        recommendation="accept",
        decidedBy=actor,
        recordedBy=LIN,
        explicit=True,
        outcome=outcome,
    )
    row.update(updates)
    row["packet"] = packet(row)
    return row


class QualificationTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "disposable.ndjson"

    def submit(self, *rows):
        return record(self.path, list(rows), {e["id"]: e["packet"] for e in rows})

    def test_deferral_is_neither_approval_nor_veto(self):
        deferred = choice(0, LIN, "defer")
        self.assertEqual(effective(self.submit(deferred), deferred), "pending")
        accepted = choice(1, HUMAN)
        self.assertEqual(effective(self.submit(accepted), deferred), "accepted")
        self.assertEqual(effective(self.submit(choice(2, SAM, "defer")), deferred), "accepted")
        self.assertEqual(effective(self.submit(choice(3, LIN, "reject")), deferred), "rejected")
        with self.assertRaises(ValueError):
            self.submit(choice(4, HUMAN, prior="fixture-3", reason="Cannot erase a rejection"))

    def test_linked_maintainer_resolution_is_scoped_and_replayable(self):
        request = choice(0, LIN, "changes")
        deferred = choice(1, SAM, "defer")
        history = self.submit(request, deferred, choice(2, HUMAN))
        self.assertEqual(effective(history, request), "pending")
        for invalid in (
            choice(
                3, SAM, prior=request["id"], reason="Agent cannot resolve this", recordedBy=HUMAN
            ),
            choice(3, HUMAN, prior=request["id"]),
            choice(3, HUMAN, prior=request["id"], reason="Different claim", claim="other"),
            choice(3, HUMAN, "defer", prior=request["id"], reason="Still open"),
        ):
            with self.assertRaises(ValueError):
                self.submit(invalid)
        resolution = choice(3, HUMAN, prior=request["id"], reason="Rechecked", recordedBy=SAM)
        linked = choice(4, HUMAN, prior=deferred["id"], reason="Reviewed")
        self.submit(resolution, linked)
        with self.path.open("rb") as stream:
            history = replay(stream)
        self.assertEqual(history[:2], [request, deferred])
        self.assertEqual(history[3]["recordedBy"], SAM)
        self.assertTrue(qualified(history, request, PROOFS, profile="checkout"))
        reverse = choice(5, HUMAN, "reverse", prior=resolution["id"], reason="Withdrawn")
        later = choice(6, SAM, "changes")
        history = self.submit(
            reverse, later, choice(7, HUMAN, prior=later["id"], reason="Rechecked")
        )
        self.assertEqual(effective(history, request), "rejected")

    def test_decision_profiles_require_matching_passes_and_an_accepted_ruling(self):
        original = choice(0)
        expected = {original["id"]: original["packet"]}
        history = record(self.path, [original], expected, profile="baseline")
        for profile in ("checkout", "baseline"):
            with self.subTest(profile=profile):
                self.assertTrue(qualified(history, original, PROOFS, profile=profile))
                self.assertFalse(qualified([], original, PROOFS, profile=profile))
                self.assertFalse(
                    qualified(history, original, PROOFS | {"G6": "FAIL"}, profile=profile)
                )
        for profile in ("preview", "unknown"):
            with self.subTest(profile=profile):
                self.assertFalse(qualified(history, original, PROOFS, profile=profile))
                with self.assertRaises(ValueError):
                    record(self.path, [original], expected, profile=profile)

    def test_reversal_and_explicit_reopening_after_restart(self):
        original = choice(0)
        self.submit(original, choice(1, SAM))
        self.assertEqual(len(self.submit(original)), 2)
        reversal = choice(2, HUMAN, "reverse", prior=original["id"], reason="Merged")
        history = self.submit(reversal, choice(3, SAM))
        self.assertEqual(effective(history, original), "rejected")
        self.assertFalse(qualified(history, original, PROOFS, profile="baseline"))
        with self.assertRaises(ValueError):
            self.submit(choice(4, SAM, "reopen", prior=reversal["id"], reason="Agent"))
        self.submit(
            choice(4, HUMAN, "reopen", prior=reversal["id"], reason="Recheck", recordedBy=SAM)
        )
        with self.path.open("rb") as stream:
            current = replay(stream)
        self.assertEqual(effective(current, original), "pending")
        self.assertEqual(current[2]["decidedBy"], HUMAN)
        self.assertEqual(current[2]["recordedBy"], LIN)
        self.assertEqual(effective(self.submit(choice(5, HUMAN)), original), "accepted")
        self.assertEqual(effective(self.submit(choice(6, SAM, "reject")), original), "rejected")

    def test_stale_inputs_and_no_implicit_signoff(self):
        event = choice(0, HUMAN, "preference")
        history = self.submit(event, choice(1, LIN, "investigate"))
        self.assertEqual(effective(history, event), "pending")
        for changed in (
            choice(0),
            choice(2, explicit=False),
            choice(2) | {"question": "Changed"},
            choice(2) | {"evidence": {"capture": digest("swap")}},
            choice(3),
        ):
            with self.assertRaises(ValueError):
                self.submit(changed)
        history = self.submit(choice(2, HUMAN))
        self.assertEqual(effective(history, event), "accepted")
        self.assertEqual(
            effective(
                history, event | {"evidence": event["evidence"] | {"review": digest("edited")}}
            ),
            "pending",
        )

    def test_invalid_batch_and_corrupt_history(self):
        with self.assertRaises(ValueError):
            self.submit(choice(0), choice(1, explicit=False))
        self.assertEqual(review.history(self.path), [])
        self.submit(choice(0))
        self.path.write_bytes(self.path.read_bytes().replace(b"fixture only", b"edited"))
        with self.assertRaisesRegex(ValueError, "history changed"):
            review.history(self.path)

    def test_final_choice_requires_all_seven_gates_and_baseline(self):
        def project(gates, profile="baseline", issuance=True):
            row = dict(
                scope="active",
                viewId="fixture",
                title="Fixture",
                chapter="case/station",
                gates={**gates, "G8": "PARTIAL"},
                media=[],
                referenceDecision={},
                selection=dict(
                    identity=digest("scan"),
                    binding=digest("task"),
                    settings={},
                    target=None,
                    overlay=None,
                ),
            )
            row["checks"] = [
                dict(gate=g, status=status, id="rubric" if g == "G7" else g, observation=g)
                for g, status in row["gates"].items()
            ]
            report = dict(views=[row], uses=[], profile=profile, snapshot=digest("snapshot"))
            review.project(
                report,
                review.history(self.path) if self.path.exists() else [],
                writable=True,
                proofs={"fixture": digest("proof")},
                issuance=issuance,
            )
            return report, next(p for p in report["proposals"] if p["gate"] == "G8")

        for gates, profile, issuance in (
            ({"G7": "PASS"}, "baseline", True),
            (PROOFS | {"G1": "PARTIAL"}, "baseline", True),
            (PROOFS, "checkout", True),
            (PROOFS, "baseline", False),
        ):
            _, proposal = project(gates, profile, issuance)
            self.assertNotIn("accept", proposal["options"])
        report, proposal = project(PROOFS)
        self.assertIn("accept", proposal["options"])
        answer = dict(id="review", packet=proposal["packet"], outcome="accept")
        response = dict(
            version=0,
            at="2026-01-01T00:00:00Z",
            source="form",
            decidedBy=HUMAN,
            recordedBy=LIN,
            explicit=True,
            answers=[answer],
        )
        with self.assertRaisesRegex(ValueError, "stale"):
            review.submit(self.path, report, dict(response, answers=[dict(answer, packet="old")]))
        with self.assertRaisesRegex(ValueError, "disabled"):
            review.submit(self.path, dict(report, profile="preview"), response)
        self.assertEqual(review.submit(self.path, report, response), 1)
        self.assertEqual(review.submit(self.path, report, response), 1)
        updated, _ = project(PROOFS)
        self.assertEqual(updated["views"][0]["gates"]["G8"], "PASS")
