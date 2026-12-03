"""Read declared ultrasound cases and project their authored chapter evidence."""

import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from .runtime import runtime_file

FAMILIES = {
    "aaa": ("Abdominal aortic aneurysm", "vascular", "aortic-screening"),
    "carotid": ("Bilateral carotid duplex", "vascular", "carotid-right"),
    "abdomen": ("Abdomen and urinary tract", "organs", "gallbladder"),
    "thyroid": ("Thyroid and cervical nodes", "organs", "thyroid-right"),
    "breast": ("Breast and axilla", "organs", "breast"),
    "pregnancy-early": ("Early pregnancy", "pregnancy", "pregnancy-early"),
    "pregnancy-first": ("11–14-week scan", "pregnancy", "pregnancy-fetus"),
    "pregnancy-mid": ("Mid-trimester anatomy", "pregnancy", "pregnancy-mid-brain"),
    "pregnancy-late": ("Third-trimester growth", "pregnancy", "pregnancy-late-biometry"),
    "echo": ("Adult transthoracic echo", "echo", None),
}


KINDS = {"normal": "Normal", "abnormal": "Finding", "limited": "Limited study"}


def load_cases(root):
    grouped = {family: [] for family in FAMILIES}
    seen = set()
    for package in dict.fromkeys(owner for _, owner, _ in FAMILIES.values()):
        folder = root / package
        for case in json.loads((folder / "cases.json").read_text()):
            key, family = case["id"], case["family"]
            if (
                not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key)
                or key == "index"
                or key in seen
                or family not in FAMILIES
                or FAMILIES[family][1] != package
            ):
                raise ValueError(f"Invalid case identity: {key} ({family})")
            seen.add(key)
            if case["kind"] not in KINDS or not case["views"] or not case["sources"]:
                raise ValueError(f"Missing worked case evidence: {key}")
            for view in case["views"]:
                path = (folder / view["image"]).resolve()
                if (
                    Path(view["image"]).is_absolute()
                    or ".." in Path(view["image"]).parts
                    or not path.is_relative_to(folder.resolve())
                    or not path.is_file()
                    or path.suffix not in {".svg", ".webp", ".png"}
                ):
                    raise ValueError(f"Missing or invalid case image: {key}/{view['image']}")
                if "illustration" in view:
                    art = view["illustration"]
                    file = Path(art["file"])
                    asset = (folder / file).resolve()
                    if (
                        file.is_absolute()
                        or ".." in file.parts
                        or file.suffix not in {".webp", ".svg"}
                        or not asset.is_relative_to(folder.resolve())
                        or not asset.is_file()
                        or sha256(asset.read_bytes()).hexdigest() != art["sha256"]
                    ):
                        raise ValueError(f"Invalid case illustration: {key}/{file}")
            for source in case["sources"]:
                if urlsplit(source["url"]).scheme not in {"https", "http"}:
                    raise ValueError(f"Invalid clinical source: {key}")
            grouped[family].append(case)
    for family, records in grouped.items():
        if {row["kind"] for row in records} != KINDS.keys():
            raise ValueError(f"Missing case pathway in {family}")
    return grouped


def evidence_index(root, groups, families, *, repo=None):
    visits = [
        {"owner": families[family][1], "record": record}
        for family, records in groups.items()
        for record in records
    ]
    root = Path(root).resolve()
    runner = runtime_file(repo if repo is not None else root.parents[2], "tours/case-evidence.mjs")
    result = subprocess.run(
        ["node", str(runner), str(root)],
        input=json.dumps(visits),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)
