"""Inventory the anatomy used by a verified portable Gallery player and both standalone apps."""

import argparse
import csv
import importlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from html import unescape
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from med_assets.artifacts import (
    HEX64,
    declared_identity,
    repo_file,
    source_path,
    unique_keys,
    verify_bytes,
    verify_payload,
)
from med_assets.ultrasound import RUBRIC_PATH, load_catalog, validate_reviews
from med_assets.ultrasound.review_archives import ReviewArchives

from assetkit.delivery import DeliveryGraph
from assetkit.registry import AssetRegistry
from assetkit.sweep_loads import SweepLoadBudgets
from assetkit.ultrasound import check_sweep_mesh_fit, standalone_mesh_slots
from assetkit.ultrasound_reviews import load_ultrasound_reviews

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
CAMPAIGN = ROOT / "records/campaigns/ultrasound-refinement"
STUDY_PATH = STUDY.relative_to(ROOT).as_posix()
PLAYER_PREFIX = "/ultrasound-player/"
COMBINED_STANDALONE_NAMESPACES = ("wave5c", "wave5e")
AXES = ("fidelity", "form", "readability", "economy")
PANCREAS_SCOPE = ("pancreas", "pancreas")
PANCREAS_QUALITY_LOCK = "pancreasQualityExceptionSha256"
PANCREAS_QUALITY_SHA256 = "e167ceea04d0591ce62b5b4d9194c99bca2992336562e359ba47c352ce0ae68e"
PANCREAS_QUALITY_DISPOSITION = "approved-donor-limited-quality-exception"
ORIGINAL_PANCREAS_REVIEW = "32f42807002ae76cd6a2fbe580e5b2823264aa0b497b7743779a7e489ff5f51f"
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
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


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
    return grade_scores(review.scores)


def grade_scores(evidence):
    scores = [evidence.get(axis) for axis in AXES]
    if any(value is not None and value < 3 for value in scores):
        return "below-target"
    if None in scores:
        return "incomplete"
    return "exemplar" if min(scores) == 4 else "qualified"


class PackedPlayer:
    """Read the public player routes from an independently pinned Gallery release."""

    def __init__(self, directory, manifest, digest):
        self.directory = directory
        self.manifest = manifest
        self.digest = digest
        if manifest.resolve() != directory / "manifest.json":
            raise ValueError("Packed player must use the release directory's manifest.json")
        raw = manifest.read_bytes()
        verify_bytes(raw, {"bytes": len(raw), "sha256": digest, "path": str(manifest)})
        self.release = json.loads(raw, object_pairs_hook=unique_keys)
        self.routes = {
            source_path(unquote(url.removeprefix(PLAYER_PREFIX))): claim
            for url, claim in self.release["routes"].items()
            if url.startswith(PLAYER_PREFIX)
            and not url.endswith("/")
            and not claim.get("localOnly")
        }

    def read(self, path):
        path = source_path(path)
        claim = self.routes[path]
        member = self.release["members"][claim["sha256"]]
        pack = member["pack"]
        if not HEX64.fullmatch(pack):
            raise ValueError(f"Invalid Gallery pack identity: {path}")
        file = repo_file(self.directory, "packs/assets/sha256/" + pack)
        with file.open("rb") as stream:
            stream.seek(member["offset"])
            raw = stream.read(claim["bytes"])
        return verify_bytes(raw, {"path": path, **claim})

    def verify(self):
        subprocess.run(
            [
                "node",
                str(ROOT / "transport/tools/gallery_release.mjs"),
                "verify",
                str(self.directory),
                "--manifest-sha256",
                self.digest,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )


def player_bytes(player, path):
    if isinstance(player, PackedPlayer):
        return player.read(path)
    return (player / path).read_bytes()


def scene_path(config, part):
    return config.get("meshPaths", {}).get(part, config["assetRoot"] + "scenes/" + part + ".mesh")


def standalone_sweeps(player):
    catalog = read_json(STUDY / "gallery-discovery/catalog.json")["tours"]
    declaration = player_bytes(player, "abdomen-tours.js").decode().strip()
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
        digest = sha256(player_bytes(player, "worked/" + override["path"])).hexdigest()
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
        digest = sha256(player_bytes(player, "worked/" + scene_path(config, part_id))).hexdigest()
        if references[ref].sha256 != digest:
            raise ValueError(f"Pregnancy source differs from the AssetKit pin: {source}/{part_id}")
        reason = (
            "The player changes geometry after loading the pinned donor. Register the case fit as a variant."
            if relation == "unmigrated-gap"
            else "The primary scene loads the exact pinned sweep part and converts scene units."
        )
        return ref, relation, reason
    return "", "", ""


def worked_scenes(player, worked_package):
    scene_reader = (
        "survey_chapter_packed.mjs"
        if isinstance(player, PackedPlayer)
        else "survey_chapter_scenes.mjs"
    )
    command = [
        "node",
        str(STUDY / scene_reader),
        str(player.directory) if isinstance(player, PackedPlayer) else str(player),
        str(worked_package / "catalog.json"),
        *([player.digest] if isinstance(player, PackedPlayer) else []),
    ]
    worked = load_catalog(worked_package)
    if worked.get("registeredAcquisitions", {}).get("waves"):
        from worked_slicer.inventory import COMBINED_DECISION, predecessor_metadata

        # Historical requirement rows describe ordinary scene parts at the preserved routes.
        legacy = predecessor_metadata(worked, read_json(COMBINED_DECISION))
        with TemporaryDirectory(prefix="worked-survey-") as temp:
            catalog_path = Path(temp) / "catalog.json"
            catalog_path.write_text(json.dumps(legacy))
            command[3] = str(catalog_path)
            return json.loads(subprocess.check_output(command))
    return json.loads(subprocess.check_output(command))


def inventory(player, *, registry=None, worked_package=None):
    standalone = standalone_sweeps(player)
    scenes = worked_scenes(player, worked_package or STUDY / "gallery-worked")
    if registry is None:
        registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
    references = {
        f"{asset.id}@{revision.id}:{export.id}": export
        for asset, revision, export in registry.iter_exports()
    }
    owners = {asset.id: asset for asset in registry.assets}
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
            relation in ("canonical", "variant", "companion-only") and not ref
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
        parts = standalone_mesh_slots(config["parts"])
        if set(config["sceneAssets"]) - set(parts):
            raise ValueError(f"Pin names an undeclared mesh slot: {unit}")
        for part in parts:
            digest = sha256(player_bytes(player, scene_path(config, part))).hexdigest()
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
                check_sweep_mesh_fit(
                    ROOT,
                    owners[pin["asset"]],
                    references[ref],
                    slot=part,
                    case=config.get("case"),
                    sweep=unit,
                    registration=pin.get("registration", "unknown"),
                    exterior=config.get("exterior"),
                    scene_mm_per_unit=config.get("voxelMm"),
                )
                add(
                    key,
                    part,
                    "primary-3d",
                    "pinned sweep mesh",
                    "5A",
                    ref=ref,
                    relation="canonical" if references[ref].variant == "normal" else "variant",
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
        if row["assetkit_relation"] in ("canonical", "variant", "companion-only")
        and row["assetkit_ref"]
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


def check_membership(label, expected, actual):
    missing = sorted(set(expected) - set(actual))
    new = sorted(set(actual) - set(expected))
    if missing or new:
        raise ValueError(f"{label}: missing {missing}; new {new}")


def index_rows(rows, key, label):
    indexed = {}
    for row in rows:
        identity = key(row)
        if identity in indexed:
            raise ValueError(f"Duplicate {label}: {identity}")
        indexed[identity] = row
    return indexed


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def require_digest(path, expected):
    digest, _ = declared_identity(path.parent, path.name)
    if digest != expected:
        raise ValueError(f"Stale or mismatched digest: {path}")


def checked_catalog(package, *, source_inputs):
    root = STUDY / package
    receipt = read_json(root / "receipt.json")
    raw = repo_file(root, "catalog.json").read_bytes()
    verify_bytes(raw, {"path": f"{package}/catalog.json", **receipt["catalog"]})
    if source_inputs != receipt["inputs"]:
        raise ValueError(f"Source inputs differ from the {package} receipt")
    return json.loads(raw, object_pairs_hook=unique_keys), receipt


def check_export(asset, revision, export, digest, *, hydrated):
    ref = f"{asset.id}@{revision.id}:{export.id}"
    if export.format != "mesh" or not HEX64.fullmatch(digest) or export.sha256 != digest:
        raise ValueError(f"AssetKit mesh digest differs from its binding: {ref}")
    if export.storage_status not in {"verified", "pointer-match"}:
        raise ValueError(f"AssetKit mesh bytes or pointer differ from its binding: {ref}")
    if hydrated:
        verify_payload(
            repo_file(ROOT, export.path),
            dict(path=export.path, sha256=digest, bytes=export.bytes),
        )
    if not asset.source_manifest:
        raise ValueError(f"Missing AssetKit owner record: {ref}")
    if export.variant != "normal":
        owner = read_json(repo_file(ROOT, asset.source_manifest))
        (declared,) = (row for row in owner["revisions"] if row["revisionId"] == revision.id)
        source_ids = declared.get("sourceIds", [])
        if (
            not isinstance(source_ids, list)
            or not source_ids
            or len(set(source_ids)) != len(source_ids)
            or set(source_ids) - {row["sourceId"] for row in owner["sources"]}
        ):
            raise ValueError(f"AssetKit variant lacks declared revision sourceIds: {ref}")


def approved_exceptions(path, proposals):
    if path is None:
        return {}
    data = read_json(path)
    if (
        data.keys() != {"version", "exceptions"}
        or type(data["version"]) is not int
        or data["version"] != 1
    ):
        raise ValueError("Invalid exception approval document")
    if not isinstance(data["exceptions"], list):
        raise ValueError("Exception approvals must be a list")
    scopes = {}
    fields = {
        "surface",
        "unit",
        "chapter",
        "role",
        "part",
        "category",
        "reason",
        "approvedBy",
        "decision",
    }
    for row in data["exceptions"]:
        if not isinstance(row, dict) or row.keys() != fields:
            raise ValueError(f"Invalid scoped exception record: {row}")
        labels = (row["unit"], row["part"], row["reason"], row["approvedBy"], row["decision"])
        if not all(isinstance(label, str) and label.strip() for label in labels):
            raise ValueError(f"Exception approval requires exact scope, reason and decision: {row}")
        scope = row["unit"], row["part"]
        if (
            row["surface"] != "sweep"
            or row["chapter"] != ""
            or row["role"] != "primary-3d"
            or not isinstance(row["category"], str)
            or row["category"] not in EXCEPTIONS
            or scope not in proposals
            or row["category"] != proposals[scope]
            or scope in scopes
        ):
            raise ValueError(f"Undocumented, stale or duplicate exception approval: {scope}")
        scopes[scope] = row
    return scopes


def check_sweep_metadata(tours, consumers, lock, references, *, hydrated=False):
    rows = index_rows(tours, lambda tour: tour["id"], "standalone sweep")
    source = index_rows(consumers, lambda consumer: consumer.id.rsplit(":", 1)[-1], "source sweep")
    expected = lock["sweeps"]
    check_membership("Standalone sweep units", expected, rows)
    check_membership("Standalone source units", expected, source)
    gaps, proposals, pinned = set(), {}, {}
    for unit, tour in rows.items():
        slots = expected[unit]["slots"]
        if tour["region"] != expected[unit]["family"]:
            raise ValueError(f"Stale standalone sweep family: {unit}")
        track = expected[unit]["track"]
        if (source[unit].id, source[unit].owner_path) != (
            f"ultrasound:sweep:{Path(track).stem}:{unit}",
            f"{STUDY_PATH}/{track}",
        ):
            raise ValueError(f"Stale standalone source owner: {unit}")
        parts = standalone_mesh_slots(tour["parts"])
        check_membership(f"Standalone slots in {unit}", slots, parts)
        source_parts = index_rows(
            source[unit].requirements, lambda row: row.id, f"source part in {unit}"
        )
        check_membership(
            f"Source slots in {unit}",
            {f"part:{part}" for part in parts},
            source_parts,
        )
        check_membership(f"Mesh digests in {unit}", slots, tour["meshSha256"])
        check_membership(f"Mesh paths in {unit}", slots, tour["meshPaths"])
        source_pins = index_rows(
            source[unit].pins, lambda row: row.requirement_id, f"source pin in {unit}"
        )
        catalog_pins = tour["sceneAssets"]
        check_membership(
            f"Source and catalog pins in {unit}",
            source_pins,
            {f"part:{part}" for part in catalog_pins},
        )
        if catalog_pins.keys() - slots.keys():
            raise ValueError(f"Pin names an undeclared mesh slot: {unit}")
        for part, original in slots.items():
            scope = unit, part
            digest = tour["meshSha256"][part]
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                raise ValueError(f"Invalid mesh digest: {unit}/{part}")
            source_path(tour["meshPaths"][part])
            declared = catalog_pins.get(part)
            category = original.removeprefix("exception:")
            if original == "gap" or original.startswith("exception:"):
                if declared is not None:
                    raise ValueError(f"Undocumented new AssetKit pin: {unit}/{part}")
                if original == "gap":
                    gaps.add(scope)
                elif category in EXCEPTIONS:
                    proposals[scope] = category
                else:
                    raise ValueError(f"Invalid proposed exception category: {unit}/{part}")
                continue
            if (
                declared is None
                or ref_key(declared) != original
                or digest != lock["protectedExportDigests"][original]
            ):
                raise ValueError(f"Protected AssetKit pin regressed: {unit}/{part}")
            pin = source_pins[f"part:{part}"]
            ref = ref_key(declared)
            actual = (pin.asset_id, pin.revision_id, pin.export_id, pin.registration)
            if actual != tuple(
                declared.get(key) for key in ("asset", "revision", "export", "registration")
            ):
                raise ValueError(f"Stale standalone pin or registration: {unit}/{part}")
            if ref not in references:
                raise ValueError(f"Unknown AssetKit pin: {unit}/{part} -> {ref}")
            asset, _, export = references[ref]
            check_sweep_mesh_fit(
                ROOT,
                asset,
                export,
                slot=part,
                case=tour.get("case"),
                sweep=unit,
                registration=pin.registration,
                exterior=tour.get("exterior"),
                scene_mm_per_unit=tour.get("voxelMm"),
            )
            check_export(*references[ref], digest, hydrated=hydrated)
            relation = "canonical" if references[ref][2].variant == "normal" else "variant"
            pinned[scope] = ref, relation
    check_membership(
        "Protected export digests",
        lock["protectedExportDigests"],
        {ref for ref, _ in pinned.values()},
    )
    return pinned, gaps, proposals


def current_chapter_pins(worked, references):
    owners = {}
    for path in sorted((STUDY / "cases").glob("*/consumer.json")):
        for consumer in read_json(path)["consumers"]:
            for pin in consumer.get("pins", []):
                scope = (
                    consumer["case"],
                    consumer["chapter"],
                    pin["requirement"].removeprefix("part:"),
                )
                ref = ref_key(pin)
                if (
                    scope in owners
                    or ref not in references
                    or references[ref][2].sha256 != pin["sha256"]
                ):
                    raise ValueError(f"Duplicate or stale worked chapter pin: {scope}")
                owners[scope] = ref
    bindings = {
        (case, chapter, part): digest
        for case, chapters in worked["chapterMeshBindings"].items()
        for chapter, parts in chapters.items()
        for part, digest in parts.items()
    }
    check_membership("Worked chapter fingerprints", owners, bindings)
    return {scope: (ref, bindings[scope]) for scope, ref in owners.items()}


def approved_pancreas_quality_exception(lock):
    if PANCREAS_QUALITY_LOCK not in lock:
        return None
    if lock[PANCREAS_QUALITY_LOCK] != PANCREAS_QUALITY_SHA256:
        raise ValueError("Wave 5A lock names an unapproved pancreas quality decision SHA-256")
    path = repo_file(CAMPAIGN, "wave-5a/pancreas-quality-exception.json")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PANCREAS_QUALITY_SHA256:
        raise ValueError(f"Stale or mismatched pancreas quality decision SHA-256: {path}")
    return json.loads(raw, object_pairs_hook=unique_keys)


def check_pancreas_quality_review(decision, reviews, references, pinned):
    ref = decision["exportRef"]
    mesh = decision["meshSha256"]
    if (
        PANCREAS_SCOPE not in pinned
        or pinned[PANCREAS_SCOPE][0] != ref
        or references[ref][2].sha256 != mesh
    ):
        raise ValueError("Pancreas quality exception requires the approved standalone export")
    if len(reviews) != 1:
        raise ValueError("Pancreas quality exception requires one exact current standalone review")
    package, row = reviews[0]
    evidence = row.get("scoreEvidence", {})
    if (
        package != decision["reviewPackage"]
        or row.get("chapter")
        or row.get("prior", False) is not False
        or row["revision"] != ref
        or row.get("meshSha256") != mesh
        or row["task"] != decision["task"]
        or row.get("scores") != decision["scores"]
        or any(
            not isinstance(evidence.get(axis), str) or not evidence[axis].strip() for axis in AXES
        )
    ):
        raise ValueError("Pancreas quality exception differs from the approved standalone review")


def check_review_bindings(worked, receipt, references, pinned, lock, quality, *, hydrated):
    rubric_sha, _ = declared_identity(ROOT, RUBRIC_PATH)
    exports_checked = set()
    below = set()
    root = STUDY / "development/asset-reviews"
    sweep_grades = defaultdict(list)
    pancreas_reviews = []
    original_pancreas_seen = False
    current = current_chapter_pins(worked, references)
    archives = ReviewArchives.read(ROOT)
    check_membership(
        "Review packages",
        lock["protectedReviews"],
        {path.parent.name for path in root.glob("*/reviews.json")},
    )
    for name, digest in lock["protectedReviews"].items():
        require_digest(repo_file(root, f"{name}/reviews.json"), digest)
    for path in sorted(root.glob("*/reviews.json")):
        name = path.parent.name
        package = validate_reviews(path, allow_lfs_pointers=not hydrated, archives=archives)
        if quality:
            # Normal validation expands aliases and removes their declaration.
            # The donor-limited decision applies only to a directly declared sweep review.
            unit, part = PANCREAS_SCOPE
            for declared in read_json(path)["records"]:
                if declared["source"] != "sweep" or declared["part"] != part:
                    continue
                aliases = declared.get("additionalUses", [])
                if aliases and (
                    declared["case"] == unit or any(use["case"] == unit for use in aliases)
                ):
                    raise ValueError(
                        "Pancreas quality exception forbids aliases to or from its approved sweep review"
                    )
        if package["rubricHash"] != rubric_sha:
            raise ValueError(f"Stale review rubric: {path}")
        if digest := package.get("measurementsSha256"):
            require_digest(repo_file(path.parent, "measurements.json"), digest)
        for row in package["records"]:
            revision = row["revision"]
            mesh = row.get("meshSha256")
            scope = row["case"], row["part"]
            if quality and row["source"] == "sweep" and scope == PANCREAS_SCOPE:
                # The protected originals package predates the current r02 task.
                if (
                    name == "originals"
                    and not original_pancreas_seen
                    and fingerprint(row) == ORIGINAL_PANCREAS_REVIEW
                ):
                    original_pancreas_seen = True
                else:
                    pancreas_reviews.append((name, row))
            if row["source"] == "sweep" and scope in pinned and not row.get("prior"):
                ref, _ = pinned[scope]
                if revision in (mesh, ref) and mesh == references[ref][2].sha256:
                    evidence = row.get("scoreEvidence", {})
                    scores = {
                        axis: score
                        for axis, score in row.get("scores", {}).items()
                        if isinstance(evidence.get(axis), str) and evidence[axis].strip()
                    }
                    sweep_grades[scope].append(grade_scores(scores))
            if mesh and "@" in revision:
                if revision not in references:
                    raise ValueError(f"Review names an unknown AssetKit export: {revision}")
                if revision not in exports_checked:
                    check_export(*references[revision], mesh, hydrated=hydrated)
                    exports_checked.add(revision)
                elif references[revision][2].sha256 != mesh:
                    raise ValueError(f"Review mesh digest differs from AssetKit: {revision}")
                if all(axis in row.get("scores", {}) for axis in AXES):
                    scores = row["scores"]
                    if any(value is not None and value < 3 for value in scores.values()):
                        key = ":".join(
                            filter(
                                None,
                                (
                                    "ultrasound",
                                    row["source"],
                                    row["case"],
                                    row.get("chapter"),
                                    row["part"],
                                ),
                            )
                        )
                        below.add((key, revision, tuple(scores[axis] for axis in AXES)))
            if row.get("chapterSha256"):
                scope = row["case"], row["chapter"], row["part"]
                if scope not in current:
                    raise ValueError(f"Review names an unknown worked chapter use: {scope}")
                active_ref, known = current[scope]
                if revision == active_ref:
                    if known != row["chapterSha256"]:
                        raise ValueError(f"Stale chapter review: {scope}")
                elif name not in lock["protectedReviews"]:
                    raise ValueError(f"New chapter review is for an inactive export: {scope}")
    for review in receipt["below_target_reviews"]:
        key = review["id"], review["ref"], tuple(review["scores"][axis] for axis in AXES)
        if key not in below:
            raise ValueError(
                f"Historical below-target review changed or disappeared: {review['id']} ({review['ref']})"
            )
    if quality:
        check_pancreas_quality_review(quality, pancreas_reviews, references, pinned)
    needing_review = []
    for scope in sorted(pinned):
        matches = sweep_grades[scope]
        status = matches[0] if len(matches) == 1 else "unrated"
        if quality and scope == PANCREAS_SCOPE:
            if status != quality["ratingStatus"]:
                raise ValueError(
                    "Pancreas quality exception requires the approved below-target rating"
                )
            continue
        if status not in ("qualified", "exemplar"):
            needing_review.append([*scope, status])
    return needing_review


def metadata_gate(
    lock, exceptions, *, hydrated=False, load_budgets=None, canonical_worked=False, worked_package=None
):
    if lock["version"] != 1:
        raise ValueError("Unsupported Wave 5 metadata version")
    survey_path = CAMPAIGN / "wave-5-survey.json"
    require_digest(survey_path, lock["surveyReceiptSha256"])
    receipt = read_json(survey_path)
    for relative, digest in lock["outOfWave"].items():
        if canonical_worked and relative == "gallery-worked/catalog.json":
            continue
        require_digest(repo_file(STUDY, relative), digest)
    # The Gallery freezer owns source-file discovery, including newly added declarations.
    sys.path.insert(0, str(ROOT / "sites/anatomy-gallery/tools"))
    try:
        discovery_inputs = importlib.import_module("ultrasound_discovery").inputs
        worked_sources = importlib.import_module("ultrasound_worked").inputs
    finally:
        sys.path.pop(0)
    require_digest(STUDY / "gallery-discovery/receipt.json", lock["discoveryReceiptSha256"])
    catalog, discovery_receipt = checked_catalog(
        "gallery-discovery", source_inputs=discovery_inputs(STUDY)
    )
    worked_package = worked_package or STUDY / "gallery-worked"
    worked_receipt = read_json(worked_package / "receipt.json")
    if worked_sources(ROOT, package=worked_package) != worked_receipt["inputs"]:
        raise ValueError("Source inputs differ from the gallery-worked receipt")
    worked = load_catalog(worked_package, worked_receipt)
    if not canonical_worked:
        worked_inputs = worked_receipt["inputs"].copy()
        worked_inputs.pop(f"{STUDY_PATH}/gallery-discovery/receipt.json")
        if (
            sha256(json.dumps(worked_inputs, sort_keys=True).encode()).hexdigest()
            != lock["workedInputsSha256"]
        ):
            raise ValueError("The declared worked-exam inputs changed outside Wave 5A")
    check_membership("Standalone playback packs", lock["sweeps"], discovery_receipt["packs"])
    registry = AssetRegistry.load(ROOT, include_legacy_adapters=False)
    references = {
        f"{asset.id}@{rev.id}:{exp.id}": (asset, rev, exp)
        for asset, rev, exp in registry.iter_exports()
    }
    if canonical_worked:
        from worked_slicer.inventory import (
            COMBINED_DECISION,
            DECISION,
            checked_catalog_scope,
            checked_combined_scope,
        )

        legacy = read_json(DECISION)
        if legacy["baselineWorkedCatalogSha256"] != lock["outOfWave"]["gallery-worked/catalog.json"]:
            raise ValueError("Canonical Worked approval differs from the historical Wave 5A catalog pin")
        decision = worked_receipt.get("closeoutDecision")
        if decision is None:
            checked_catalog_scope(worked, registry, legacy)
            approved_standalone_routes(worked)
        elif decision == COMBINED_DECISION.relative_to(ROOT).as_posix():
            combined = read_json(COMBINED_DECISION)
            checked_combined_scope(worked, registry, legacy, combined)
            approved_standalone_routes(worked, combined)
        else:
            raise ValueError(f"Unsupported canonical Worked closeout decision: {decision}")
    graph = DeliveryGraph.load(ROOT, include_legacy_adapters=False, registry=registry)
    if load_budgets is not None:
        load_budgets.validate_consumers(graph.consumers)
    sweeps = (consumer for consumer in graph.consumers if consumer.kind == "ultrasound-sweep")
    pinned, gaps, proposals = check_sweep_metadata(
        catalog["tours"], sweeps, lock, references, hydrated=hydrated
    )
    owners = {references[ref][0].source_manifest for ref in lock["protectedExportDigests"]}
    check_membership("Pinned AssetKit owner records", owners, lock["pinnedOwnerRecords"])
    for relative, digest in lock["pinnedOwnerRecords"].items():
        require_digest(repo_file(ROOT, relative), digest)
    exceptions = exceptions or repo_file(ROOT, lock["exceptionDecisions"])
    require_digest(exceptions, lock["exceptionDecisionsSha256"])
    approved = approved_exceptions(exceptions, proposals)
    quality = approved_pancreas_quality_exception(lock)
    needing_review = check_review_bindings(
        worked, receipt, references, pinned, lock, quality, hydrated=hydrated
    )
    results = dict(
        pinned=len(pinned),
        structuralGaps=sorted(gaps),
        pendingExceptions=sorted(proposals.keys() - approved.keys()),
        pinnedUsesNeedingTaskReview=needing_review,
        approvedExceptions=[approved[scope] for scope in sorted(approved)],
        belowTargetReviews=receipt["below_target_reviews"],
    )
    if quality:
        results["approvedQualityExceptions"] = [quality]
    return registry, worked, pinned, results


def standalone_namespace(url):
    wave, slash, _ = url.removeprefix(PLAYER_PREFIX).partition("/")
    return wave if url.startswith(PLAYER_PREFIX) and slash and wave in COMBINED_STANDALONE_NAMESPACES else None


def approved_standalone_routes(worked, decision=None):
    waves = worked.get("registeredAcquisitions", {}).get("waves", {})
    approved = worked.get("standaloneRoutes", {})
    if not waves:
        if approved:
            raise ValueError("Standalone additions require the combined canonical Worked approval")
        return {}
    from worked_slicer.inventory import COMBINED_DECISION, COMBINED_WAVE

    if waves.keys() != {COMBINED_WAVE}:
        raise ValueError("Unsupported canonical Worked waves for standalone additions")
    decision = decision or read_json(COMBINED_DECISION)
    if any(standalone_namespace(url) is None for url in approved):
        raise ValueError("Combined standalone route is outside its approved Wave 5C and Wave 5E namespaces")
    if fingerprint(approved) != decision["standaloneRoutesSha256"]:
        raise ValueError("Combined standalone route claims differ from the closeout decision")
    pins = decision["standaloneReleaseFilesSha256"]
    check_membership("Combined standalone namespace pins", COMBINED_STANDALONE_NAMESPACES, pins)
    for wave in COMBINED_STANDALONE_NAMESPACES:
        files = {
            source_path(url.removeprefix(PLAYER_PREFIX)): [claim["sha256"], claim["bytes"]]
            for url, claim in approved.items() if standalone_namespace(url) == wave and not url.endswith("/")
        }
        if fingerprint(files) != pins[wave]:
            raise ValueError(f"Combined standalone files differ from the approved {wave} checkpoint")
    return approved


def check_release_files(
    player, manifest, expected_digest, worked, standalone_files_sha, *, load_budgets=None
):
    raw = manifest.read_bytes()
    if sha256(raw).hexdigest() != expected_digest:
        raise ValueError("Release manifest differs from the independently pinned SHA-256")
    release = json.loads(raw, object_pairs_hook=unique_keys)
    if release["version"] != 1:
        raise ValueError("Unsupported Gallery release manifest version")
    routes = {
        source_path(url.removeprefix(PLAYER_PREFIX)): claim
        for url, claim in release["routes"].items()
        if url.startswith(PLAYER_PREFIX) and not url.endswith("/") and not claim.get("localOnly")
    }
    if "abdomen-tours.js" not in routes:
        raise ValueError("Release manifest lacks the standalone sweep declaration")
    if isinstance(player, PackedPlayer):
        if player.digest != expected_digest:
            raise ValueError("Packed player differs from the independently pinned SHA-256")
        player.verify()
    else:
        check_membership(
            "Portable player files",
            routes,
            {
                path.relative_to(player).as_posix()
                for path in player.rglob("*")
                if not path.is_dir()
            },
        )
        for path, claim in routes.items():
            verify_payload(repo_file(player, path), {"path": path, **claim})
    worked_files = {
        f"worked/{path}": (digest, claim["bytes"])
        for digest, claim in worked["objects"].items()
        for path in claim["paths"]
    }
    check_membership(
        "Worked player release files",
        worked_files,
        {path for path in routes if path.startswith("worked/")},
    )
    for path, expected in worked_files.items():
        if expected != (routes[path]["sha256"], routes[path]["bytes"]):
            raise ValueError(f"Release file differs from its worked catalog binding: {path}")
    approved = approved_standalone_routes(worked)
    wave_routes = {url: claim for url, claim in release["routes"].items()
                   if standalone_namespace(url) is not None and not claim.get("localOnly")}
    check_membership("Combined standalone release routes", approved, wave_routes)
    if wave_routes != approved:
        raise ValueError("Combined standalone release claims differ from the approved catalog")
    standalone_files = {
        path: [claim["sha256"], claim["bytes"]]
        for path, claim in routes.items()
        if not path.startswith("worked/") and PLAYER_PREFIX + path not in approved
    }
    if fingerprint(standalone_files) != standalone_files_sha:
        raise ValueError("Standalone render inputs differ from the reviewed release checkpoint")
    if load_budgets is not None:
        standalone_routes = {
            url.removeprefix(PLAYER_PREFIX): claim
            for url, claim in release["routes"].items()
            if (url == PLAYER_PREFIX.rstrip("/") or url.startswith(PLAYER_PREFIX))
            and not url.startswith(PLAYER_PREFIX + "worked/")
            and url not in approved
        }
        load_budgets.verify_release(standalone_sweeps(player), standalone_routes)
    return len(routes)


def inventory_key(row):
    return tuple(row[field] for field in (*FIELDS[:4], "role", "part"))


def read_inventory_rows(raw, label):
    rows = csv.DictReader(StringIO(raw.decode(), newline=""), strict=True)
    if tuple(rows.fieldnames or ()) != FIELDS:
        raise ValueError(f"Unexpected {label} columns")
    indexed = index_rows(rows, inventory_key, f"{label} row")
    if any(None in row or None in row.values() for row in indexed.values()):
        raise ValueError(f"Malformed {label} row")
    return indexed


def retained_inventory(baseline):
    receipt = read_json(CAMPAIGN / "wave-5-survey.json")
    raw = verify_bytes(
        baseline.read_bytes(),
        dict(path=str(baseline), sha256=receipt["csv_sha256"], bytes=receipt["csv_bytes"]),
    )
    return read_inventory_rows(raw, "retained inventory")


def check_release_rows(baseline, rows, pinned, lock):
    before = retained_inventory(baseline)
    after = index_rows(
        (
            {field: "" if row[field] is None else str(row[field]) for field in FIELDS}
            for row in rows
        ),
        inventory_key,
        "release inventory row",
    )
    check_inventory_rows(before, after, pinned, lock)


def check_inventory_rows(before, after, pinned, lock):
    check_membership("Release inventory rows", before, after)
    changes = index_rows(
        lock["changedSweepRows"],
        lambda row: (row["unit"], row["part"]),
        "authorized standalone change",
    )
    for key, old in before.items():
        actual = after[key]
        if actual["surface"] != "sweep":
            if actual != old:
                raise ValueError(f"Stale out-of-wave inventory row: {key}")
            continue
        scope = actual["unit"], actual["part"]
        binding = pinned.get(scope)
        if binding and (actual["assetkit_ref"], actual["assetkit_relation"]) != binding:
            raise ValueError(f"Release differs from the current standalone pin: {key}")
        if change := changes.pop(scope, None):
            if actual == old or actual != old | change["fields"]:
                raise ValueError(f"Stale authorized standalone inventory change: {key}")
        elif actual != old:
            raise ValueError(f"Undocumented standalone inventory change: {key}")
    if changes:
        raise ValueError(f"Missing authorized standalone changes: {sorted(changes)}")


def adjudicate_rows(rows, lock, results):
    decisions = index_rows(
        lock["structuralDecisions"], lambda row: (row["unit"], row["part"]), "structural decision"
    )
    approvals = {(row["unit"], row["part"]): row for row in results["approvedExceptions"]}
    gaps = {tuple(scope) for scope in results["structuralGaps"]}
    for row in rows:
        if row["surface"] != "sweep":
            continue
        scope = row["unit"], row["part"]
        if decision := decisions.pop(scope, None):
            if scope not in gaps or row["assetkit_relation"] != "exception":
                raise ValueError(f"Stale structural decision: {scope}")
            repo_file(ROOT, decision["decision"].split("#")[0])
            row.update(
                assetkit_relation="unmigrated-gap",
                exception_category="",
                reason=decision["reason"],
                target_wave="5A",
            )
        elif approval := approvals.pop(scope, None):
            if row["assetkit_relation"] != "exception":
                raise ValueError(f"Stale exception disposition: {scope}")
            row.update(exception_category=approval["category"], reason=approval["reason"])
        elif scope in gaps and row["assetkit_relation"] != "unmigrated-gap":
            raise ValueError(f"Missing structural decision: {scope}")
    if decisions or approvals:
        raise ValueError("One or more adjudicated uses is absent from the release")


def apply_release_dispositions(rows, pinned, lock, results):
    adjudicate_rows(rows, lock, results)
    needs_review = {
        (unit, part): status for unit, part, status in results["pinnedUsesNeedingTaskReview"]
    }
    dispositions = {}
    quality = next(iter(results.get("approvedQualityExceptions", [])), None)
    for row in rows:
        scope = row["unit"], row["part"]
        if row["surface"] != "sweep" or scope not in pinned:
            continue
        if quality and scope == PANCREAS_SCOPE:
            if (
                any(row[key] != value for key, value in quality["scope"].items())
                or row["assetkit_ref"] != quality["exportRef"]
                or row["assetkit_relation"] != pinned[scope][1]
                or row["review_id"] != quality["reviewId"]
                or row["rating_status"] != quality["ratingStatus"]
                or any(str(row[axis]) != str(quality["scores"][axis]) for axis in AXES)
                or row["exception_category"]
                or scope in needs_review
            ):
                raise ValueError("Pancreas quality exception differs from the raw inventory row")
            row.update(reason=quality["reason"], target_wave="")
            dispositions[scope] = PANCREAS_QUALITY_DISPOSITION
            continue
        if row["rating_status"] not in ("qualified", "exemplar"):
            needs_review.setdefault(scope, row["rating_status"])
        if scope in needs_review:
            row.update(rating_status=needs_review[scope], target_wave="5A")
        dispositions[scope] = row["rating_status"]
    if quality and PANCREAS_SCOPE not in dispositions:
        raise ValueError("Approved pancreas quality use is absent from the release inventory")
    results["pinnedUsesNeedingTaskReview"] = [
        [*scope, status] for scope, status in sorted(needs_review.items())
    ]
    return dispositions


def csv_bytes(rows):
    sink = StringIO(newline="")
    writer = csv.DictWriter(sink, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return sink.getvalue().encode()


def preview_approvals(path):
    data = read_json(path)
    required = {
        "version",
        "previousLockSha256",
        "previousRawInventorySha256",
        "previousReleaseReceiptSha256",
        "manifestSha256",
        "slots",
    }
    if (
        not isinstance(data, dict)
        or not required <= data.keys() <= required | {"dependencies"}
        or type(data["version"]) is not int
        or data["version"] != 1
        or not isinstance(data["slots"], list)
    ):
        raise ValueError("Invalid Wave 5A preview approvals")
    for field in required - {"version", "slots"}:
        if not isinstance(data[field], str) or not HEX64.fullmatch(data[field]):
            raise ValueError(f"Invalid approved SHA-256: {field}")
    slot_fields = {"unit", "part", "ref", "sha256"}
    for row in data["slots"]:
        if (
            not isinstance(row, dict)
            or not slot_fields <= row.keys() <= slot_fields | {"effectiveRating"}
            or not all(isinstance(row[field], str) and row[field].strip() for field in slot_fields)
            or not HEX64.fullmatch(row["sha256"])
        ):
            raise ValueError(f"Invalid preview slot approval: {row}")
        if "effectiveRating" in row:
            rating = row["effectiveRating"]
            if (
                not isinstance(rating, dict)
                or rating.keys() != {"before", "after"}
                or (rating["before"] is not None and not isinstance(rating["before"], str))
                or not isinstance(rating["after"], str)
                or rating["before"] == rating["after"]
            ):
                raise ValueError(f"Invalid effective rating approval: {row['unit']}/{row['part']}")
    slots = index_rows(data["slots"], lambda row: (row["unit"], row["part"]), "approved slot")
    return data, slots


def apply_preview_dependencies(lock, approved, *, has_slots):
    scalar_fields = {
        "standaloneReleaseFilesSha256",
        "discoveryReceiptSha256",
        PANCREAS_QUALITY_LOCK,
    }
    mapping_fields = {"pinnedOwnerRecords", "protectedReviews"}
    allowed = scalar_fields | mapping_fields if has_slots else {"standaloneReleaseFilesSha256"}
    if not isinstance(approved, dict) or approved.keys() - allowed:
        raise ValueError("Invalid dependency approvals for the preview scope")
    for field, value in approved.items():
        if field in scalar_fields:
            if not isinstance(value, str) or not HEX64.fullmatch(value) or value == lock.get(field):
                raise ValueError(f"Invalid or unchanged dependency approval: {field}")
            lock[field] = value
            continue
        if not isinstance(value, dict) or not value:
            raise ValueError(f"Invalid dependency approvals: {field}")
        for name, digest in value.items():
            source_path(name)
            record = lock[field]
            if digest is None and field == "pinnedOwnerRecords" and name in record:
                del record[name]
            elif (
                not isinstance(digest, str)
                or not HEX64.fullmatch(digest)
                or record.get(name) == digest
            ):
                raise ValueError(f"Invalid or unchanged dependency approval: {field}/{name}")
            else:
                record[name] = digest


def sweep_inventory_key(lock, scope):
    unit, part = scope
    sweep = lock["sweeps"].get(unit)
    if sweep is None or part not in sweep["slots"]:
        raise ValueError(f"Approved scope is not an existing standalone slot: {unit}/{part}")
    return ("sweep", sweep["family"], unit, "", "primary-3d", part)


def preview_row_changes(lock, baseline, previous, candidate, slots):
    check_membership("Candidate inventory rows", previous, candidate)
    if list(previous) != list(candidate):
        raise ValueError("Candidate inventory row order differs from the previous inventory")
    approved = {sweep_inventory_key(lock, scope): scope for scope in slots}
    changes = index_rows(
        lock["changedSweepRows"],
        lambda row: (row["unit"], row["part"]),
        "authorized standalone change",
    )
    matched = set()
    for key, row in candidate.items():
        if row == previous[key]:
            continue
        if key not in approved:
            raise ValueError(f"Unapproved raw inventory row change: {key}")
        unit, part = scope = approved[key]
        matched.add(scope)
        old = baseline[key]
        fields = {field: value for field, value in row.items() if old[field] != value}
        if fields:
            changes[scope] = dict(unit=unit, part=part, fields=fields)
        else:
            changes.pop(scope, None)
    return list(changes.values()), matched


def previous_release_dispositions(receipt, previous, pinned, lock):
    if (
        not isinstance(receipt, dict)
        or type(receipt.get("verifiedPortableFiles")) is not int
        or receipt["verifiedPortableFiles"] <= 0
        or receipt.get("verifiedInventoryRows") != len(previous)
        or receipt.get("pinned") != len(pinned)
    ):
        raise ValueError("Previous receipt does not match the hydrated inventory and pins")
    pending = receipt.get("pinnedUsesNeedingTaskReview")
    if not isinstance(pending, list) or any(
        not isinstance(row, list)
        or len(row) != 3
        or not all(isinstance(value, str) for value in row)
        or tuple(row[:2]) not in pinned
        or row[2] not in ("unrated", "recorded", "incomplete", "below-target")
        for row in pending
    ):
        raise ValueError("Invalid pending task dispositions in the previous release receipt")
    quality = approved_pancreas_quality_exception(lock)
    if receipt.get("approvedQualityExceptions", []) != ([quality] if quality else []):
        raise ValueError("Previous release receipt differs from its approved pancreas quality use")
    rows = [row.copy() for row in previous.values()]
    results = receipt.copy()
    dispositions = apply_release_dispositions(rows, pinned, lock, results)
    if pending != results["pinnedUsesNeedingTaskReview"]:
        raise ValueError("Previous release receipt has inconsistent pending task dispositions")
    verify_bytes(
        csv_bytes(rows),
        dict(
            path="previous adjudicated inventory",
            sha256=receipt["adjudicatedInventorySha256"],
            bytes=receipt["adjudicatedInventoryBytes"],
        ),
    )
    return dispositions


def check_preview_dispositions(previous, candidate, slots, raw_changes):
    effective_changes = {}
    for scope in sorted(previous.keys() | candidate.keys()):
        old, new = previous.get(scope), candidate.get(scope)
        if old == new:
            continue
        if scope not in slots:
            raise ValueError(
                f"Unapproved effective task disposition change: {scope}: {old} -> {new}"
            )
        effective_changes[scope] = {"before": old, "after": new}
    expected = {
        scope: row["effectiveRating"] for scope, row in slots.items() if "effectiveRating" in row
    }
    for scope, rating in expected.items():
        if effective_changes.get(scope) != rating:
            raise ValueError(f"Effective task disposition differs from its approval: {scope}")
    quality_changes = {
        scope
        for scope, change in effective_changes.items()
        if PANCREAS_QUALITY_DISPOSITION in change.values()
    }
    if quality_changes - expected.keys():
        raise ValueError("Pancreas quality disposition change requires exact approval")
    missing = sorted(effective_changes.keys() - raw_changes - expected.keys())
    if missing:
        raise ValueError(
            f"Effective-only task disposition changes require exact approval: {missing}"
        )
    check_membership(
        "Approved inventory or disposition changes", slots, raw_changes | expected.keys()
    )


def preview_lock(lock, approvals, slots, baseline, previous, previous_receipt, player, manifest):
    if type(lock["version"]) is not int or lock["version"] != 1:
        raise ValueError("Unsupported previous Wave 5 metadata version")
    check_membership("Previous inventory rows", baseline, previous)
    previous_pins = {}
    for unit, sweep in lock["sweeps"].items():
        for part, ref in sweep["slots"].items():
            if ref == "gap" or ref.startswith("exception:"):
                continue
            scope = unit, part
            key = sweep_inventory_key(lock, scope)
            relation = previous[key]["assetkit_relation"]
            if relation not in {"canonical", "variant"}:
                raise ValueError(f"Previous inventory lacks its protected pin: {key}")
            previous_pins[scope] = ref, relation
    check_membership(
        "Previous protected export digests",
        {ref for ref, _ in previous_pins.values()},
        lock["protectedExportDigests"],
    )
    check_inventory_rows(baseline, previous, previous_pins, lock)
    previous_dispositions = previous_release_dispositions(
        previous_receipt, previous, previous_pins, lock
    )

    candidate = deepcopy(lock)
    apply_preview_dependencies(candidate, approvals.get("dependencies", {}), has_slots=bool(slots))
    digests = candidate["protectedExportDigests"]
    for (unit, part), approval in slots.items():
        sweep_inventory_key(lock, (unit, part))
        ref, digest = approval["ref"], approval["sha256"]
        if ref == "gap" or ref.startswith("exception:") or digests.get(ref, digest) != digest:
            raise ValueError(f"Invalid or conflicting approved pin digest: {unit}/{part} -> {ref}")
        candidate["sweeps"][unit]["slots"][part] = ref
        digests[ref] = digest
    used = {
        ref
        for sweep in candidate["sweeps"].values()
        for ref in sweep["slots"].values()
        if ref != "gap" and not ref.startswith("exception:")
    }
    candidate["protectedExportDigests"] = {ref: digests[ref] for ref in used}
    load_budgets = SweepLoadBudgets.read(ROOT, required=True)
    registry, worked, pinned, results = metadata_gate(
        candidate, None, hydrated=True, load_budgets=load_budgets
    )
    check_release_files(
        player,
        manifest,
        approvals["manifestSha256"],
        worked,
        candidate["standaloneReleaseFilesSha256"],
        load_budgets=load_budgets,
    )
    rows, _ = inventory(player, registry=registry)
    raw = read_inventory_rows(csv_bytes(rows), "candidate inventory")
    changes, raw_changes = preview_row_changes(candidate, baseline, previous, raw, slots)
    candidate["changedSweepRows"] = changes
    check_inventory_rows(baseline, raw, pinned, candidate)
    dispositions = apply_release_dispositions(rows, pinned, candidate, results)
    check_preview_dispositions(previous_dispositions, dispositions, slots, raw_changes)
    return candidate


def preview_lock_cli(argv):
    parser = argparse.ArgumentParser(
        description="Print a prospective Wave 5A metadata lock after checking the hydrated candidate",
        epilog=(
            "Approvals JSON requires version (1), previousLockSha256, previousRawInventorySha256 "
            "(from the prior release gate), previousReleaseReceiptSha256, manifestSha256, "
            "and slots [{unit, part, ref, sha256}]. For effective-only rating changes, the slot "
            "requires effectiveRating {before, after}. "
            "Optional dependencies pin changed standaloneReleaseFilesSha256, discoveryReceiptSha256, "
            "pinnedOwnerRecords (path to digest or null for removal), and protectedReviews "
            "(package to digest). The exact pancreasQualityExceptionSha256 requires a matching "
            "effectiveRating approval. Empty slots permit a standalone release fingerprint change."
        ),
    )
    parser.add_argument(
        "player", type=Path, help="Portable player or packed Gallery release directory"
    )
    parser.add_argument(
        "--packed", action="store_true", help="Read the player directly from Gallery packs"
    )
    parser.add_argument("manifest", type=Path, help="Candidate Gallery release manifest")
    parser.add_argument("--baseline", type=Path, required=True, help="Retained original survey CSV")
    parser.add_argument(
        "--previous-inventory", type=Path, required=True, help="Previous raw survey CSV"
    )
    parser.add_argument(
        "--previous-release-receipt",
        type=Path,
        required=True,
        help="Previous hydrated gate-release JSON",
    )
    parser.add_argument(
        "--approvals", type=Path, required=True, help="Exact approved slots and input identities"
    )
    parser.add_argument(
        "--previous-lock",
        type=Path,
        default=CAMPAIGN / "wave-5-metadata.json",
        help="Previous metadata lock, defaulting to the campaign lock",
    )
    args = parser.parse_args(argv)
    try:
        approvals, slots = preview_approvals(args.approvals)
        lock_raw = args.previous_lock.read_bytes()
        if sha256(lock_raw).hexdigest() != approvals["previousLockSha256"]:
            raise ValueError("Previous lock differs from the independently pinned SHA-256")
        previous_raw = args.previous_inventory.read_bytes()
        if sha256(previous_raw).hexdigest() != approvals["previousRawInventorySha256"]:
            raise ValueError("Previous raw inventory differs from the independently pinned SHA-256")
        receipt_raw = args.previous_release_receipt.read_bytes()
        if sha256(receipt_raw).hexdigest() != approvals["previousReleaseReceiptSha256"]:
            raise ValueError(
                "Previous hydrated release receipt differs from the independently pinned SHA-256"
            )
        receipt = json.loads(receipt_raw, object_pairs_hook=unique_keys)
        if (
            not isinstance(receipt, dict)
            or receipt.get("rawInventorySha256") != approvals["previousRawInventorySha256"]
        ):
            raise ValueError(
                "Previous hydrated release receipt differs from the pinned raw inventory SHA-256"
            )
        player = args.player.resolve()
        if args.packed:
            player = PackedPlayer(player, args.manifest, approvals["manifestSha256"])
        candidate = preview_lock(
            json.loads(lock_raw, object_pairs_hook=unique_keys),
            approvals,
            slots,
            retained_inventory(args.baseline),
            read_inventory_rows(previous_raw, "previous inventory"),
            receipt,
            player,
            args.manifest,
        )
        print(json.dumps(candidate, indent=2, sort_keys=True))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        csv.Error,
        subprocess.CalledProcessError,
    ) as exc:
        parser.exit(1, f"Wave 5A lock preview failed: {exc}\n")


def gate_cli(mode):
    parser = argparse.ArgumentParser(
        description=f"Validate Wave 5A {mode.removeprefix('gate-')} inputs"
    )
    parser.add_argument("--exceptions", type=Path, help="Exact approved exception records")
    parser.add_argument(
        "--require-closed",
        action="store_true",
        help="Require all standalone slots to have a qualified pin or an approved exception",
    )
    hydrated = mode == "gate-release"
    if hydrated:
        parser.add_argument(
            "player", type=Path, help="Verified portable ultrasound-player directory"
        )
        parser.add_argument(
            "--packed", action="store_true", help="Use the packed Gallery release as player input"
        )
        parser.add_argument("manifest", type=Path, help="Gallery release manifest")
        parser.add_argument(
            "--manifest-sha256", required=True, help="Independently pinned release identity"
        )
        parser.add_argument(
            "--inventory-csv", type=Path, help="Write the adjudicated inventory to a new file"
        )
        parser.add_argument("--baseline", type=Path, required=True, help="Retained survey CSV")
    if not hydrated:
        parser.add_argument("--canonical-worked", action="store_true", help="Validate the canonical Worked catalog")
        parser.add_argument("--worked-package", type=Path, help="Validate a selected canonical Worked package")
    args = parser.parse_args(sys.argv[2:])
    try:
        lock = read_json(CAMPAIGN / "wave-5-metadata.json")
        load_budgets = SweepLoadBudgets.read(ROOT, required=True) if hydrated else None
        registry, worked, pinned, results = metadata_gate(
            lock, args.exceptions, hydrated=hydrated, load_budgets=load_budgets,
            canonical_worked=getattr(args, "canonical_worked", False),
            worked_package=getattr(args, "worked_package", None),
        )
        if hydrated:
            player = args.player.resolve()
            if args.packed:
                player = PackedPlayer(player, args.manifest, args.manifest_sha256)
            results["verifiedPortableFiles"] = check_release_files(
                player,
                args.manifest,
                args.manifest_sha256,
                worked,
                lock["standaloneReleaseFilesSha256"],
                load_budgets=load_budgets,
            )
            rows, _ = inventory(player, registry=registry)
            check_release_rows(args.baseline, rows, pinned, lock)
            results["rawInventorySha256"] = sha256(csv_bytes(rows)).hexdigest()
            apply_release_dispositions(rows, pinned, lock, results)
            current = csv_bytes(rows)
            results["adjudicatedInventorySha256"] = sha256(current).hexdigest()
            results["adjudicatedInventoryBytes"] = len(current)
            results["verifiedInventoryRows"] = len(rows)
            if args.inventory_csv:
                with args.inventory_csv.open("xb") as output:
                    output.write(current)
            results["outsidePortableRelease"] = ["standalone cardiac", "carotid duplex"]
        print(json.dumps(results, indent=2, sort_keys=True))
        if args.require_closed and any(
            results.get(field)
            for field in ("structuralGaps", "pendingExceptions", "pinnedUsesNeedingTaskReview")
        ):
            parser.exit(
                1, "Wave 5A remains open: unresolved structural slots, exceptions or task reviews\n"
            )
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Wave 5A gate failed: {exc}\n")


def main():
    if sys.argv[1:2] == ["gate-worked-release"]:
        from worked_slicer.inventory import cli

        cli(sys.argv[2:])
        return
    if sys.argv[1:2] == ["mesh-preflight"]:
        from mesh_preflight import cli

        cli(sys.argv[2:])
        return
    if sys.argv[1:2] == ["preview-lock"]:
        preview_lock_cli(sys.argv[2:])
        return
    if sys.argv[1:2] in (["gate-metadata"], ["gate-release"]):
        gate_cli(sys.argv[1])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "player", type=Path, help="ultrasound-player directory from a verified Gallery export"
    )
    parser.add_argument("csv", type=Path, help="CSV to write or verify")
    parser.add_argument(
        "--manifest-sha256", help="Verify and read the packed Gallery release directly"
    )
    parser.add_argument(
        "--summary", type=Path, help="Also write or verify the compact survey receipt"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    player = args.player.resolve()
    if args.manifest_sha256:
        player = PackedPlayer(player, player / "manifest.json", args.manifest_sha256)
        player.verify()
    rows, summary = inventory(player)
    payload = csv_bytes(rows)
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
