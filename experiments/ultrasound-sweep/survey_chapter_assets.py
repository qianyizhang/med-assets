"""Inventory the anatomy used by a verified portable Gallery player and both standalone apps."""

import argparse
import csv
import json
import subprocess
from collections import Counter, defaultdict
from hashlib import sha256
from html import unescape
from io import StringIO
from pathlib import Path

from med_assets.artifacts import unique_keys

from assetkit.registry import AssetRegistry
from assetkit.ultrasound_reviews import load_ultrasound_reviews

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
AXES = ("fidelity", "form", "readability", "economy")
WAVES = dict(organs="5B", aaa="5C", vascular="5C", pregnancy="5D", echo="5E")
FIELDS = (
    "surface",
    "family",
    "unit",
    "chapter",
    "title",
    "description",
    "part",
    "role",
    "occurrences",
    "representation",
    "assetkit_relation",
    "assetkit_ref",
    "review_id",
    *AXES,
    "rating_status",
    "exception_category",
    "reason",
    "target_wave",
)
EXCEPTIONS = {
    "diffuse-interface": "Diffuse layer, fluid space or tissue interface modeled by the acquisition.",
    "acoustic-phenomenon": "Modeled acoustic effect used to explain the acquisition.",
    "signal-measurement": "Acquisition-specific signal or measurement overlay.",
    "procedural-motion": "Parameterized time evolution, with a separate requirement for the anatomical base.",
}
DIFFUSE = {
    "fluid pocket",
    "fluid pocket boundary",
    "fluid_span",
    "cul-de-sac fluid",
    "nearest fluid",
    "maternal interface",
    "subcutaneous fat",
    "retromammary fat",
    "retromammary_fat",
    "breast_fat",
    "deep_fat",
    "pectoral fascia",
    "echogenic septum",
    "strap muscle",
}
ACOUSTIC = {"bowel gas", "bowel gas shadow", "posterior enhancement", "clavicular shadow"}
PREGNANCY_SWEEPS = {
    "early": "pregnancy-early",
    "first": "pregnancy-fetus",
    "mid": "pregnancy-mid-brain",
    "late": "pregnancy-late-presentation",
}


def read_json(path):
    return json.loads(path.read_bytes())


def ref_key(pin):
    return f"{pin['asset']}@{pin['revision']}:{pin['export']}"


def review_key(review):
    ref = review.export_ref
    return ref_key(ref.model_dump()) if ref else ""


def grade(review):
    if review is None:
        return "unrated"
    if review.binding_status != "verified":
        return "recorded"
    scores = [review.scores.get(axis) for axis in AXES]
    if any(value is not None and value < 3 for value in scores):
        return "below-target"
    if None in scores:
        return "incomplete"
    return "exemplar" if min(scores) == 4 else "qualified"


def scene_file(root, config, part):
    path = config.get("meshPaths", {}).get(part, config["assetRoot"] + "scenes/" + part + ".mesh")
    return root / path


def standalone_sweeps(player):
    catalog = read_json(STUDY / "gallery-discovery/catalog.json")["tours"]
    declaration = (player / "abdomen-tours.js").read_text().strip()
    prefix = "const abdomenTours = "
    if not declaration.startswith(prefix) or not declaration.endswith(";"):
        raise ValueError("Invalid standalone abdomenTours declaration")
    delivered = json.loads(declaration[len(prefix) : -1], object_pairs_hook=unique_keys)
    if delivered != catalog:
        raise ValueError(
            "Delivered standalone sweep catalog differs from gallery-discovery/catalog.json"
        )
    return delivered


def fully_pinned_worked_chapters(rows):
    pinned, gaps = set(), set()
    for row in rows:
        if row["surface"] != "worked" or row["role"] not in ("primary-3d", "section-input"):
            continue
        chapter = (row["unit"], row["chapter"])
        if row["assetkit_relation"] == "unmigrated-gap":
            gaps.add(chapter)
        elif row["role"] == "primary-3d" and row["assetkit_relation"] != "exception":
            pinned.add(chapter)
    return len(pinned - gaps)


def pregnancy_source(visit, part, sweeps, player, references):
    stage, kind = visit.split("-")[1:]
    source = PREGNANCY_SWEEPS[stage]
    part_id = None
    relation = "canonical"
    if part == "Fetal surface":
        if (stage in ("early", "first") and kind != "normal") or (
            stage == "mid" and kind == "abnormal"
        ):
            return "", "", ""
        part_id = "embryo" if stage == "early" else "fetus"
        relation = "unmigrated-gap"
    elif part == "Placenta" and stage != "early":
        part_id = "placenta"
    elif part == "Umbilical cord" and stage != "early" and (stage, kind) != ("mid", "abnormal"):
        part_id = "umbilical_cord" if stage == "first" else "cord"
        if stage == "mid":
            source = "pregnancy-mid-abdomen"
    if part_id is None:
        return "", "", ""
    config = sweeps[source]
    if override := config.get("workedSceneMeshes", {}).get(part_id):
        digest = sha256((player / "worked" / override["path"]).read_bytes()).hexdigest()
        if digest != override["sha256"]:
            raise ValueError(f"Worked geometry override differs: {source}/{part_id}")
        matches = [ref for ref, export in references.items() if export.sha256 == digest]
        if len(matches) == 1:
            return (
                matches[0],
                "unmigrated-gap",
                "Worked override matches a different AssetKit revision by digest only.",
            )
        return (
            "",
            "unmigrated-gap",
            "Worked override differs from the standalone pin and has no unique AssetKit match.",
        )
    if pin := config.get("sceneAssets", {}).get(part_id):
        ref = ref_key(pin)
        digest = sha256(scene_file(player / "worked", config, part_id).read_bytes()).hexdigest()
        if references[ref].sha256 != digest:
            raise ValueError(f"Pregnancy source differs from the AssetKit pin: {source}/{part_id}")
        reason = (
            "The player changes geometry after loading the pinned donor. Register the case fit as a variant."
            if relation == "unmigrated-gap"
            else "The primary scene loads the exact pinned sweep part and converts scene units."
        )
        return ref, relation, reason
    return "", "", ""


def inventory(player):
    standalone = standalone_sweeps(player)
    worked_catalog_path = STUDY / "gallery-worked/catalog.json"
    scenes = json.loads(
        subprocess.check_output(
            [
                "node",
                str(STUDY / "survey_chapter_scenes.mjs"),
                str(player),
                str(worked_catalog_path),
            ]
        )
    )
    registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
    references = {
        f"{asset.id}@{revision.id}:{export.id}": export
        for asset, revision, export in registry.iter_exports()
    }
    mesh_refs = defaultdict(list)
    for ref, export in references.items():
        if export.format == "mesh" and export.sha256:
            mesh_refs[export.sha256].append(ref)
    reviews = load_ultrasound_reviews(ROOT, registry)
    review_index = defaultdict(list)
    for review in reviews:
        review_index[review.case, review.chapter or "", review_key(review), review.part].append(
            review
        )
    rows = []
    units = {}
    seen = set()

    def add(
        key,
        part,
        role,
        representation,
        wave,
        *,
        occurrences=1,
        ref="",
        relation="",
        reason="",
        category="",
        review_part=None,
    ):
        if (key, role, part) in seen:
            raise ValueError(f"Duplicate inventory part: {key}/{role}/{part}")
        seen.add((key, role, part))
        if (ref and ref not in references) or (
            relation in ("canonical", "companion-only") and not ref
        ):
            raise ValueError(f"Missing AssetKit export: {ref}")
        if not category and not relation:
            if part.casefold() in DIFFUSE:
                category = "diffuse-interface"
            elif part.casefold() in ACOUSTIC:
                category = "acoustic-phenomenon"
            elif part == "Right peripheral flow" and key[2] == "breast-axillary-node":
                category = "signal-measurement"
        if category:
            if ref or relation:
                raise ValueError(f"Exception cannot stand in for a pinned part: {key}/{part}")
            reason, relation = EXCEPTIONS[category], "exception"
        relation = relation or "unmigrated-gap"
        matches = review_index[key[2], key[3], ref, review_part or part]
        review = matches[0] if len(matches) == 1 else None
        rating = grade(review)
        needs_task_review = (
            role in ("primary-3d", "section-input")
            and relation != "exception"
            and rating not in ("qualified", "exemplar")
        )
        row = dict(zip(FIELDS[:4], key, strict=True))
        title, description = units[key]
        row.update(
            title=title,
            description=description,
            part=part,
            role=role,
            occurrences=occurrences,
            representation=representation,
            assetkit_relation=relation,
            assetkit_ref=ref,
            review_id=review.id if review else "",
            rating_status=rating,
            exception_category=category,
            reason=reason,
            target_wave=wave
            if relation == "unmigrated-gap" or needs_task_review or rating == "below-target"
            else "",
        )
        row.update({axis: review.scores.get(axis) if review else "" for axis in AXES})
        rows.append(row)

    sweeps = {row["id"]: row for row in scenes["sweeps"]}
    for config in standalone:
        unit = config["id"]
        key = ("sweep", config["region"], unit, "")
        labels = ", ".join(frame["label"] for frame in config["keyframes"])
        units[key] = config["title"], labels
        parts = ["torso", *(part["id"] for part in config["parts"])]
        if set(config["sceneAssets"]) - set(parts):
            raise ValueError(f"Pin names an undeclared mesh slot: {unit}")
        for part in parts:
            digest = sha256(scene_file(player, config, part).read_bytes()).hexdigest()
            if digest != config["meshSha256"][part]:
                raise ValueError(
                    f"Portable sweep bytes differ from the delivered digest: {unit}/{part}"
                )
            pin = config["sceneAssets"].get(part)
            if pin:
                ref = ref_key(pin)
                if references[ref].sha256 != digest:
                    raise ValueError(
                        f"Portable sweep bytes differ from the pinned export: {unit}/{part}"
                    )
                add(
                    key,
                    part,
                    "primary-3d",
                    "pinned sweep mesh",
                    "5A",
                    ref=ref,
                    relation="canonical",
                )
            else:
                matches = mesh_refs[digest]
                ref = matches[0] if len(matches) == 1 else ""
                add(
                    key,
                    part,
                    "primary-3d",
                    "unbound sweep mesh",
                    "5A",
                    ref=ref,
                    reason="Same bytes as an AssetKit export. The consumer has no explicit pin."
                    if ref
                    else "",
                )

    companions = defaultdict(list)
    for path in sorted((STUDY / "cases").glob("*/consumer.json")):
        for consumer in read_json(path)["consumers"]:
            requirements = {item["id"]: item for item in consumer["requirements"]}
            if not consumer.get("pins"):
                continue
            for pin in consumer["pins"]:
                ref = ref_key(pin)
                if references[ref].sha256 != pin["sha256"]:
                    raise ValueError(
                        f"Companion pin differs from the registered export: {consumer['id']}/{ref}"
                    )
                requirement = requirements[pin["requirement"]]
                companions[consumer["case"], consumer["chapter"]].append(
                    (
                        consumer["id"],
                        requirement["id"].removeprefix("part:"),
                        ref,
                        requirement["description"],
                    )
                )

    for visit in scenes["worked"]:
        owner = visit["owner"]
        unit = visit["id"]
        for chapter in visit["chapters"]:
            key = ("worked", visit["family"], unit, chapter["id"])
            units[key] = unescape(chapter["title"]), unescape(chapter["description"])
            for part, occurrences in chapter["parts"].items():
                ref, relation, reason = "", "", ""
                if owner == "pregnancy":
                    ref, relation, reason = pregnancy_source(unit, part, sweeps, player, references)
                representation = {
                    "organs": "analytic surfaces and fitted exterior",
                    "vascular": "lofted tubes and fitted exterior",
                    "aaa": "registered case mesh",
                    "pregnancy": "case field or retained surface",
                    "echo": "cardiac cycle or fitted torso",
                }[owner]
                add(
                    key,
                    part,
                    "primary-3d",
                    representation,
                    WAVES[owner],
                    occurrences=occurrences,
                    ref=ref,
                    relation=relation,
                    reason=reason,
                )
            for part in sorted(set(chapter["scanParts"]) - chapter["parts"].keys()):
                add(key, part, "section-input", "case acquisition label", WAVES[owner])
            for part in sorted(set(chapter["signals"])):
                add(
                    key,
                    part,
                    "overlay",
                    "modeled signal or caliper",
                    WAVES[owner],
                    category="signal-measurement",
                )
            if owner == "echo":
                add(
                    key,
                    "Cardiac cycle",
                    "motion",
                    "procedural deformation",
                    WAVES[owner],
                    category="procedural-motion",
                )
            companion_uses = companions.pop((unit, chapter["id"]), [])
            for consumer, part, ref, description in companion_uses:
                role = "comparison" if consumer.endswith(":pathology") else "companion"
                add(
                    key,
                    part,
                    role,
                    "pinned comparison mesh",
                    WAVES[owner],
                    ref=ref,
                    relation="companion-only",
                    reason=description,
                )
    if companions:
        raise ValueError(f"Companions refer to missing chapters: {list(companions)}")

    for unit, view in scenes["cardiacViews"].items():
        key = ("cardiac", view["group"], unit, "")
        units[key] = view["label"], "Probe window in the shared registered heart and torso."
        for part, count in scenes["cardiacParts"].items():
            add(key, part, "primary-3d", "cardiac cycle or fitted torso", "5E", occurrences=count)
        add(
            key,
            "Cardiac cycle",
            "motion",
            "procedural deformation",
            "5E",
            category="procedural-motion",
        )

    protocol = read_json(STUDY / "carotid-survey/protocol.json")
    source = read_json(STUDY / "carotid-survey/source-manifest.json")["files"]
    for station in protocol["stations"]:
        side = station["side"]
        key = ("carotid-duplex", side, station["id"], "")
        units[key] = station["label"], station["description"]
        for name in sorted(source):
            part = name.removesuffix(".npz")
            if name.endswith(".npz") and not part.startswith(
                "left-" if side == "right" else "right-"
            ):
                if part == "skin":
                    add(key, part, "primary-3d", "atlas skin display and contact surface", "5C")
                else:
                    add(key, part, "section-input", "atlas acquisition geometry", "5C")
        add(
            key,
            side + " stitched lumen",
            "reconstruction",
            "derived from tracked sections",
            "5C",
            reason="Keep the replayable output bound to a governed source anatomy and acquisition.",
        )
        for part in ("Color Doppler", "Spectral Doppler", "Calipers"):
            add(
                key,
                part,
                "overlay",
                "modeled signal or caliper",
                "5C",
                category="signal-measurement",
            )

    rows.sort(key=lambda row: tuple(row[name] for name in (*FIELDS[:4], "role", "part")))
    active = {
        row["assetkit_ref"]
        for row in rows
        if row["assetkit_relation"] in ("canonical", "companion-only") and row["assetkit_ref"]
    }
    mesh_reviews = [review for review in reviews if review.kind == "mesh"]
    by_role = defaultdict(list)
    for row in rows:
        by_role[row["surface"], row["role"]].append(row)
    primary = by_role["worked", "primary-3d"]
    summary = dict(
        units=dict(sorted(Counter(key[0] for key in units).items())),
        rows=len(rows),
        by_relation=dict(sorted(Counter(row["assetkit_relation"] for row in rows).items())),
        by_surface={
            surface: dict(
                sorted(
                    Counter(
                        row["assetkit_relation"] for row in rows if row["surface"] == surface
                    ).items()
                )
            )
            for surface in sorted({key[0] for key in units})
        },
        gap_rows_by_wave=dict(
            sorted(
                Counter(
                    row["target_wave"]
                    for row in rows
                    if row["assetkit_relation"] == "unmigrated-gap"
                ).items()
            )
        ),
        active_export_refs=len(active),
        active_exports_with_verified_mesh_review=len(
            active
            & {review_key(review) for review in mesh_reviews if review.binding_status == "verified"}
        ),
        active_mesh_reviews=dict(
            sorted(
                Counter(
                    grade(review) for review in mesh_reviews if review_key(review) in active
                ).items()
            )
        ),
        rated_inventory_rows=dict(
            sorted(Counter(row["rating_status"] for row in rows if row["review_id"]).items())
        ),
        pinned_primary_uses_needing_task_review_by_wave=dict(
            sorted(
                Counter(
                    row["target_wave"]
                    for row in rows
                    if row["assetkit_relation"] in ("canonical", "variant", "adapted-downstream")
                    and row["target_wave"]
                ).items()
            )
        ),
        mesh_reviews=dict(sorted(Counter(grade(review) for review in mesh_reviews).items())),
        below_target_reviews=[
            dict(id=review.id, ref=review_key(review), scores=review.scores)
            for review in mesh_reviews
            if grade(review) == "below-target"
        ],
        worked_visits=len(scenes["worked"]),
        worked_primary_mesh_rows=len(primary),
        worked_chapters_with_exact_primary=len(
            {
                (row["unit"], row["chapter"])
                for row in primary
                if row["assetkit_relation"] == "canonical"
            }
        ),
        worked_chapters_with_fitted_assetkit_donor=len(
            {
                (row["unit"], row["chapter"])
                for row in primary
                if row["assetkit_relation"] == "unmigrated-gap" and row["assetkit_ref"]
            }
        ),
        worked_chapters_with_companion=len(
            {
                (row["unit"], row["chapter"])
                for row in rows
                if row["assetkit_relation"] == "companion-only"
            }
        ),
        worked_chapters_fully_pinned=fully_pinned_worked_chapters(rows),
    )
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "player", type=Path, help="ultrasound-player directory from a verified Gallery export"
    )
    parser.add_argument("csv", type=Path, help="CSV to write or verify")
    parser.add_argument(
        "--summary", type=Path, help="Also write or verify the compact survey receipt"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows, summary = inventory(args.player.resolve())
    sink = StringIO(newline="")
    writer = csv.DictWriter(sink, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    payload = sink.getvalue().encode()
    summary["csv_sha256"], summary["csv_bytes"] = sha256(payload).hexdigest(), len(payload)
    outputs = [(args.csv, payload)]
    if args.summary:
        outputs.append(
            (args.summary, (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode())
        )
    for path, data in outputs:
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        elif not path.is_file() or path.read_bytes() != data:
            parser.exit(1, f"Survey data differs: {path}\n")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
