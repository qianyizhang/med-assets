"""Assemble the Development workbench from the teaching delivery and retained reviews."""

import json
import shutil
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path

from med_assets.ultrasound import (
    RUBRIC_PATH,
    chapter_mesh_bindings,
    recipe_hashes,
    validate_reviews,
    worked_breast_recipe_hashes,
)
from med_assets.ultrasound.review_archives import ReviewArchives
from med_assets.ultrasound.sweep import validate_mesh

from .receipts import STUDY


class OrientationSections(HTMLParser):
    """Read the section bindings that the composed player itself uses."""

    def __init__(self):
        super().__init__()
        self.heading = False
        self.title = ""
        self.sections = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.heading = True
        if tag == "a" and "data-chapter" in attrs and "data-sweep" in attrs:
            self.sections.append(
                dict(
                    id=attrs["data-chapter"],
                    sweep=attrs["data-sweep"],
                    start=int(attrs["data-start"]),
                    end=int(attrs["data-end"]),
                )
            )

    def handle_endtag(self, tag):
        if tag == "h1":
            self.heading = False

    def handle_data(self, data):
        if self.heading:
            self.title += data


def teaching_tours(destination, cases, sweeps):
    regions = {
        "aaa": "abdomen",
        "abdomen": "abdomen",
        "thyroid": "neck",
        "carotid": "neck",
        "breast": "breast",
        "echo": "heart",
    }
    visits = [
        dict(
            id=case["id"],
            title=case["title"],
            url=case["url"],
            caseId=case["id"],
            region="pregnancy"
            if case["family"].startswith("pregnancy-")
            else regions[case["family"]],
        )
        for case in cases
    ]
    available = {sweep["id"] for sweep in sweeps}
    for key, region, url in [
        ("liver-orientation", "abdomen", "composed-tour/index.html"),
        ("thyroid-orientation", "neck", "tours/thyroid-orientation/index.html"),
    ]:
        page = destination / url
        if not page.is_file():
            continue
        reader = OrientationSections()
        reader.feed(page.read_text())
        sweep_ids = list(dict.fromkeys(section["sweep"] for section in reader.sections))
        if not sweep_ids:  # A partial study can include an availability handoff at an old URL.
            continue
        if not set(sweep_ids) <= available:
            raise ValueError(f"Tour {key} points to a missing sweep: {sweep_ids}")
        visits.append(
            dict(
                id=key,
                title=reader.title.strip(),
                region=region,
                url=url,
                sweepIds=sweep_ids,
                sections=reader.sections,
            )
        )
    return visits


def write_asset_inventory(repo: Path, destination, grouped, families, evidence, tours):
    rubric = repo / RUBRIC_PATH
    target = destination / "development"
    target.mkdir(exist_ok=True)
    records = []
    for family, cases in grouped.items():
        for case in cases:
            key = case["id"]
            chapters = [
                {
                    k: chapter[k]
                    for k in (
                        "id",
                        "title",
                        "evidenceFrame",
                        "sourceSweep",
                        "exemplar",
                        "pathology",
                    )
                    if k in chapter
                }
                for chapter in evidence[key]
            ]
            records.append(
                dict(
                    id=key,
                    family=family,
                    owner=families[family][1],
                    title=case["title"],
                    familyTitle=families[family][0],
                    url=f"tours/{family}/{key}.html",
                    chapters=chapters,
                    record=case,
                )
            )
    reviews = []
    source = repo / STUDY / "development/asset-reviews"
    archives = ReviewArchives.read(repo)
    for path in sorted(source.glob("*/reviews.json")):
        document = validate_reviews(path, archives=archives)
        relative = path.parent.relative_to(source.parent)
        package = target / relative
        shutil.copytree(path.parent, package, dirs_exist_ok=True)
        archives.materialize(path.parent, package, document.get("evidenceSha256", {}))
        (package / path.name).write_text(json.dumps(document, separators=(",", ":")) + "\n")
        reviews.append((relative / path.name).as_posix())
    shutil.copyfile(rubric, target / "asset-rubric.md")
    sweep_hashes = {}
    files = {}
    for sweep in tours:
        parts = {}
        for part in ["torso", *(part["id"] for part in sweep["parts"])]:
            default = Path(sweep["assetRoot"]) / "scenes" / (part + ".mesh")
            path = destination / sweep.get("meshPaths", {}).get(part, default)
            if path not in files:
                files[path] = sha256(path.read_bytes()).hexdigest()
            parts[part] = files[path]
        sweep_hashes[sweep["id"]] = parts
    manifest = dict(
        version=1,
        cases=records,
        teachingTours=teaching_tours(destination, records, tours),
        reviews=reviews,
        sweepHashes=sweep_hashes,
        rubricHash=sha256(rubric.read_bytes()).hexdigest(),
        recipeHashes=recipe_hashes(
            destination, {row["owner"] for row in records}, records, rubric=rubric
        ),
    )
    chapter_meshes = chapter_mesh_bindings(destination, evidence, validate_mesh=validate_mesh)
    if chapter_meshes:
        manifest["chapterMeshBindings"] = chapter_meshes
    worked_recipes = worked_breast_recipe_hashes(destination, records, tours)
    if worked_recipes:
        manifest["workedRecipeHashes"] = worked_recipes
    (target / "asset-inventory.json").write_text(json.dumps(manifest, separators=(",", ":")) + "\n")
