"""Small on-disk fixtures for the current teaching record contract."""
import json

from med_assets.teaching import ASSESSMENTS, SELECTIONS, assessment_digest


def write_fixture(repo, relative, value):
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return path


def install_assessments(repo, rows, *, selected_task):
    owner = "reviews/fixture/assessment.json"
    attribution = {"date": "2026-11-22", "evaluator": "Fixture reviewer", "rubric": {"revision": "fixture"}}
    write_fixture(repo, owner, {"schemaVersion": 1, **attribution, "assessments": [row for _, row in rows]})
    records = []
    for task_id, row in rows:
        record = {
            "path": row["export"]["path"], "taskId": task_id,
            "base": {"path": owner, "sha256": assessment_digest(row)},
            "sha256": assessment_digest({"owner": owner, "attribution": attribution, "assessment": row, "taskId": task_id}),
        }
        records.append(record)
    selected = next(row for row in records if row["taskId"] == selected_task)
    write_fixture(repo, ASSESSMENTS, {"schemaVersion": 1, "attributions": {}, "assessments": records})
    claim = next(row["export"] for task_id, row in rows if task_id == selected_task)
    write_fixture(repo, SELECTIONS, {
        "schemaVersion": 1, "families": {"fixture-family": {"label": "Fixture family"}},
        "collections": [{"id": "fixture", "label": "Fixture", "families": [{"id": "fixture-family", "exports": [
            {"ref": {"asset":"anatomy:fixture:review","revision":"r01","export":"main"},
             "sha256":claim["sha256"], "bytes":claim["bytes"], "taskId": selected_task, "assessmentSha256": selected["sha256"]},
        ]}]}],
    })
