"""Project verified standalone teaching uses without changing their source records."""

import json
import math
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode

from med_assets.ultrasound_review import AXES
from worked_slicer.schema import ACCURACY_FILES

TORSO_BATCH = "asset-reviews/pregnancy-torsos-wave-5a/reviews.json"
TORSO_STAGES = {
    "Early pregnancy": "7–12 weeks",
    "Late first trimester": "7–12 weeks",
    "Mid-trimester": "20 weeks",
    "Third trimester": "32 weeks",
}
WORKED_OVERLAY_ORIGIN = "http://127.0.0.1:8875"


def project_worked_overlay(path, manifest_sha256):
    raw = path.read_bytes()
    receipt = json.loads(raw)
    if receipt["version"] != 1 or receipt["baselineManifestSha256"] != manifest_sha256:
        raise ValueError("Worked overlay receipt belongs to a different Gallery release")
    routes = (path.parent / "routes.json").read_bytes()
    if sha256(routes).hexdigest() != receipt["routesSha256"]:
        raise ValueError("Worked overlay route index differs from its receipt")
    receipt_sha256 = sha256(raw).hexdigest()
    verification = path.parent / "verification/verification.json"
    proof = json.loads(verification.read_bytes()) if verification.is_file() else None
    if proof is not None and (proof["status"] != "passed" or proof["overlayReceiptSha256"] != receipt_sha256):
        raise ValueError("Worked overlay verification belongs to a different receipt")

    visits = []
    for visit in receipt["visits"]:
        route = visit["route"]
        key = visit["id"]
        if not (
            re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key)
            and re.fullmatch(r"/ultrasound-player/worked/tours/[a-z0-9-]+/[a-z0-9-]+\.html", route)
            and route.endswith(f"/{key}.html")
            and route in receipt["replacedRoutes"]
        ):
            raise ValueError("Invalid opt-in Worked route")
        links = {}
        if proof:
            evidence = proof["visits"][key]
            for name, file in ACCURACY_FILES:
                if name not in evidence:
                    continue
                relative = f"verification/{key}/{file}"
                if sha256((path.parent / relative).read_bytes()).hexdigest() != evidence[name]:
                    raise ValueError(f"Worked overlay accuracy receipt changed: {key}/{file}")
                links[name] = f"{WORKED_OVERLAY_ORIGIN}/{relative}"
            if not links:
                raise ValueError(f"Missing Worked overlay accuracy receipt: {key}")
        chapters = [dict(chapter, url=(f"{WORKED_OVERLAY_ORIGIN}{route}?" + urlencode({
            "chapter": chapter["id"], "frame": chapter["frame"],
        }) + "#exam")) for chapter in visit["chapters"]]
        held = visit.get("heldChapters", {})
        visits.append(dict(id=key, title=visit["title"], chapters=chapters, evidence=links,
                           heldChapters=held))
    return dict(
        status="Verified" if proof else "Assembled",
        controlChapters=proof["controls"] if proof else None,
        receiptSha256=receipt_sha256,
        receiptUrl=f"{WORKED_OVERLAY_ORIGIN}/overlay-receipt.json",
        verificationUrl=f"{WORKED_OVERLAY_ORIGIN}/verification/verification.json" if proof else None,
        visits=visits,
    )


def project_worked_acquisition_frames(cases, registered):
    """Project canonical playback frames independently of the historical review frames."""
    if registered is None:
        return {}
    indexed = {case["id"]: case for case in cases}
    result = {}
    for visit in registered["visits"]:
        key = visit["id"]
        case = indexed.get(key)
        if case is None or visit["route"] != f"/ultrasound-player/worked/{case['url']}":
            raise ValueError(f"Canonical Worked route differs from Coverage: {key}")
        chapter_frames = {chapter["id"]: chapter["frame"] for chapter in visit["chapters"]}
        held = visit.get("heldChapters", {})
        chapters = {chapter["id"] for chapter in case["chapters"]}
        if (chapter_frames.keys() & held.keys()
                or chapters != chapter_frames.keys() | held.keys()
                or any(type(frame) is not int or frame < 0 for frame in chapter_frames.values())):
            raise ValueError(f"Canonical Worked chapters differ from Coverage: {key}")
        result[key] = chapter_frames
    return result


def export_key(pin):
    return "{asset}@{revision}:{export}".format(**pin)


def pose_frames(path):
    prefix = "const sweep = "
    raw = path.read_text().strip()
    if not raw.startswith(prefix) or not raw.endswith(";"):
        raise ValueError(f"Unrecognized pose declaration: {path}")
    return json.loads(raw[len(prefix) : -1])


def saved_frames(review, measurements, sweep, binding):
    """Read the named use's sealed view index, with legacy frame-named witnesses."""
    if not review:
        return []
    saved = measurements.get("savedViews", {}).get(sweep, {})
    if (
        saved.get("ref") == binding
        and saved.get("display", {}).get("sha256") == review["meshSha256"]
    ):
        frames = []
        for view in saved.get("views", []):
            if isinstance(view, dict):
                frame = view.get("frame")
            else:
                match = re.fullmatch(re.escape(sweep) + r"-(\d+)", view)
                frame = int(match[1]) if match else None
            if type(frame) is int:
                frames.append(frame)
        if frames:
            return list(dict.fromkeys(frames))
    comparison = review.get("comparison", {})
    frames = []
    for view in [comparison, *comparison.get("views", [])]:
        image = Path(view.get("candidate", "")).stem
        match = re.match(r"(?:[0-9a-z-]+-)?" + re.escape(sweep) + r"-(\d+)(?:-|$)|^(\d+)-", image)
        if match:
            frames.append(int(match[1] or match[2]))
    return list(dict.fromkeys(frames))


def verified_placement(tour, pin, frames, frame, common, context, probe):
    """Use the packed player pose and native fit that passed the release gate."""
    if not pin or pin.get("registration") != "native" or not 0 <= frame < len(frames):
        return None
    pose = frames[frame]
    try:
        contact, width, beam = [pose[key] for key in ("contact", "width", "beam")]
        if not all(
            len(v) == 3 and all(math.isfinite(n) for n in v) for v in (contact, width, beam)
        ):
            return None
        if not all(math.isclose(math.hypot(*v), 1, abs_tol=1e-4) for v in (width, beam)):
            return None
        if abs(sum(a * b for a, b in zip(width, beam, strict=True))) > 1e-4:
            return None
        dimensions = dict(common, voxelMm=tour.get("voxelMm", common["voxelMm"]))
        dimensions["sectorDepthMm"] = pose.get(
            "imagingDepthMm", tour.get("sectorDepthMm", common["sectorDepthMm"])
        )
        if not all(
            math.isfinite(dimensions[k]) and dimensions[k] > 0 for k in ("voxelMm", "sectorDepthMm")
        ):
            return None
        shape = tour.get("fieldShape", "sector")
        probe_type = tour.get("probeType", "curved")
        if (probe_type, shape) == ("linear", "rectangle"):
            dimensions["fieldWidthMm"] = tour["fieldWidthMm"]
            if not math.isfinite(dimensions["fieldWidthMm"]) or dimensions["fieldWidthMm"] <= 0:
                return None
        elif (probe_type, shape) != ("curved", "sector"):
            return None
        rig = pose.get("contactRig")
        return dict(
            frame=frame,
            pose=dict(contact=contact, width=width, beam=beam),
            dimensions=dimensions,
            shape=shape,
            probe=probe if probe_type == "curved" else None,
            contactRig={"faceElevationMm": rig["faceElevationMm"]} if rig else None,
            context=context,
        )
    except (KeyError, TypeError, ValueError):
        return None


def current_reviews(target, manifest, tours):
    result = {}
    for path in manifest["reviews"]:
        document = json.loads((target / path).read_text())
        if document["rubricHash"] != manifest["rubricHash"]:
            continue
        measures = Path(path).with_name("measurements.json")
        measurements = (
            json.loads((target / measures).read_text())
            if document.get("measurementsSha256")
            else {}
        )
        for record in document["records"]:
            if record["source"] != "sweep" or record.get("prior"):
                continue
            sweep, part = record["case"], record["part"]
            tour = tours.get(sweep, {})
            pin = tour.get("sceneAssets", {}).get(part)
            if not pin:
                continue
            digest = manifest["sweepHashes"][sweep][part]
            binding = export_key(pin)
            if record.get("meshSha256") != digest or record["revision"] not in (digest, binding):
                continue
            key = (sweep, part)
            previous = result.get(key)
            if previous is None or (record["reviewedOn"], path) > (
                previous[0]["reviewedOn"],
                previous[1],
            ):
                result[key] = record, path, measurements
    return result


def geometry_groups(keys, uses, *, batch=None):
    groups = {}
    for key in keys:
        use = uses[key]
        geometry = use["geometry"]
        group = groups.setdefault(geometry, dict(key=geometry, title=use["label"], uses=[]))
        if batch == TORSO_BATCH:
            group["title"] = TORSO_STAGES[use["stage"]]
        group["uses"].append(key)
    order = list(TORSO_STAGES.values())
    return (
        sorted(groups.values(), key=lambda group: order.index(group["title"]))
        if batch == TORSO_BATCH
        else list(groups.values())
    )


def project_review(player, tours, manifest, release_files):
    """Read only inputs previously verified by the Wave 5 gate and review loader."""
    indexed = {tour["id"]: tour for tour in tours}
    reviews = current_reviews(player / "development", manifest, indexed)
    common = json.loads((player / "scenes/geometry.json").read_text())
    probe = {
        name: {
            "path": f"scenes/{name}.mesh",
            "sha256": release_files[f"scenes/{name}.mesh"]["sha256"],
        }
        for name in ("lens", "housing", "relief")
    }
    uses = {}
    batches = defaultdict(lambda: defaultdict(list))
    owners = defaultdict(list)
    for sweep, tour in sorted(indexed.items()):
        frames = pose_frames(player / tour["assetRoot"] / "sweep.js")
        labels = {part["id"]: part["label"] for part in tour["parts"]}
        for part, pin in sorted(tour["sceneAssets"].items()):
            digest = manifest["sweepHashes"][sweep][part]
            scale = tour.get("voxelMm", common["voxelMm"])
            key = f"sweep/{sweep}//{part}/1"
            binding = export_key(pin)
            record, batch, measurements = reviews.get((sweep, part), (None, None, {}))
            evidence_frames = saved_frames(record, measurements, sweep, binding)
            context_id = tour["organ"] if part == "torso" else "torso"
            mesh = tour["meshPaths"][part]
            context = (
                dict(
                    path=tour["meshPaths"][context_id],
                    sha256=manifest["sweepHashes"][sweep][context_id],
                )
                if context_id != part
                else None
            )
            placement = (
                verified_placement(tour, pin, frames, evidence_frames[0], common, context, probe)
                if evidence_frames
                else None
            )
            stage = tour.get("pregnancyStage", {}).get("name")
            substitutions = [
                dict(
                    binding=item["substituteBinding"],
                    frame=item["frame"],
                    observation=item["observation"],
                    evidence=Path(batch).with_name("measurements.json").as_posix(),
                )
                for item in measurements.get("substitutions", [])
                if item.get("targetSweep") == sweep
                and item.get("targetBinding") == binding
                and item.get("frame") in evidence_frames
                and item.get("substituteBinding")
                and item["substituteBinding"] != binding
                and item.get("observation")
            ]
            scores = {
                axis: record["scores"][axis]
                for axis in sorted(AXES)
                if record
                and record.get("scoreEvidence", {}).get(axis)
                and record.get("scores", {}).get(axis) is not None
            }
            uses[key] = dict(
                sweep=sweep,
                part=part,
                binding=binding,
                geometry=f"{digest}/{float(scale)}",
                scale=scale,
                sha256=digest,
                mesh=mesh,
                stage=stage,
                label=labels.get(part, "Patient exterior"),
                title=tour["title"],
                batch=batch,
                frames=evidence_frames,
                placement=placement,
                task=record["task"] if record else None,
                witness=record.get("comparison", {}).get("candidate") if record else None,
                scores=scores,
                substitutions=substitutions,
            )
            owners[f"{pin['asset']}/{part}"].append(key)
            if batch:
                batches[batch][part].append(key)
    return dict(
        uses=uses,
        batches={
            batch: {part: geometry_groups(keys, uses, batch=batch) for part, keys in parts.items()}
            for batch, parts in sorted(batches.items())
        },
        owners={key: geometry_groups(keys, uses) for key, keys in sorted(owners.items())},
    )


def project_coverage(rows, cases, gate, worked_waves):
    """Count acquisition units from the same survey rows used by the release gate."""
    approvals = {(r["unit"], r["part"]): r for r in gate["approvedExceptions"]}
    pending = {tuple(scope) for scope in gate["pendingExceptions"]}
    needs_review = {
        (unit, part): grade for unit, part, grade in gate["pinnedUsesNeedingTaskReview"]
    }
    sweeps = {}
    other = defaultdict(list)
    for row in rows:
        surface, unit, part = (row[key] for key in ("surface", "unit", "part"))
        if surface != "sweep":
            other[surface].append(row)
            continue
        sweep = sweeps.setdefault(unit, dict(id=unit, title=row["title"], parts=[]))
        scope = unit, part
        approval = approvals.get(scope)
        reason = row["reason"]
        if approval:
            state = "exception"
        elif scope in pending:
            state, reason = "gap", "Proposed exception needs approval."
        elif row["assetkit_relation"] == "unmigrated-gap":
            state = "gap"
        elif scope in needs_review:
            state = "below" if needs_review[scope] == "below-target" else "pending"
        else:
            state = "ready"
        sweep["parts"].append(dict(id=part, state=state, reason=reason, approval=approval))
    bands = dict(ready=[], pending=[], gap=[])
    for sweep in sweeps.values():
        states = {part["state"] for part in sweep["parts"]}
        band = "gap" if "gap" in states else "pending" if states & {"pending", "below"} else "ready"
        bands[band].append(sweep)

    case_waves = {case["id"]: worked_waves[case["owner"]] for case in cases}
    surfaces = {
        "worked": [
            (wave, "chapters", [row for row in other["worked"] if case_waves[row["unit"]] == wave])
            for wave in sorted(set(case_waves.values()))
        ],
        "carotid-duplex": [("5C", "stations", other["carotid-duplex"])],
        "cardiac": [("5E", "views", other["cardiac"])],
    }
    return dict(
        wave="5A",
        bands=bands,
        scopes={
            surface: [
                dict(
                    wave=wave,
                    unit=unit,
                    total=len({(row["unit"], row["chapter"]) for row in scope}),
                    gaps=sum(row["assetkit_relation"] == "unmigrated-gap" for row in scope),
                )
                for wave, unit, scope in groups
            ]
            for surface, groups in surfaces.items()
        },
    )


def project_assets(rows, cases, review, registry, repo, staging):
    """Expose exact declared uses and recipes, and return their local source paths."""
    from med_assets.artifacts import repo_file, source_path

    case_records = {case["id"]: case for case in cases}
    owners = defaultdict(lambda: defaultdict(dict))
    source_paths = set()
    for row in rows:
        binding = row["assetkit_ref"]
        if not binding or row["assetkit_relation"] not in (
            "canonical",
            "variant",
            "companion-only",
        ):
            continue
        asset_id, _, version = binding.rpartition("@")
        revision_id, _, export_id = version.partition(":")
        exports = owners[asset_id][revision_id]
        if export_id not in exports:
            asset, revision, export = registry.resolve_export(asset_id, revision_id, export_id)
            if asset.source_manifest:
                source_paths.add(asset.source_manifest)
            recipe = None
            if revision.recipe:
                relative = source_path(revision.recipe)
                source_paths.add(relative)
                path = repo_file(repo, relative, exists=False)
                if not path.is_file():
                    relative = (Path(asset.owner_dir) / relative).as_posix()
                    source_paths.add(relative)
                    path = repo_file(repo, relative, exists=False)
                if path.is_file():
                    recipe = "recipes/" + relative + ".txt"
                    target = staging / recipe
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
            exports[export_id] = dict(id=export.id, path=export.path, recipe=recipe, uses=[])
        use = None
        if row["surface"] == "sweep":
            key = f"sweep/{row['unit']}//{row['part']}/1"
            use = review["uses"].get(key)
            if use:
                acquisition = f"index.html?sweep={use['sweep']}"
                if use["frames"]:
                    acquisition += f"&frame={use['frames'][0]}"
                use = dict(
                    key=key,
                    title=use["title"],
                    acquisition=acquisition,
                    comparison=bool(use["task"]),
                    part=use["label"],
                )
        elif row["surface"] == "worked":
            case = case_records[row["unit"]]
            chapter = next(
                chapter for chapter in case["chapters"] if chapter["id"] == row["chapter"]
            )
            acquisition = f"worked/{case['url']}?chapter={chapter['id']}"
            if chapter.get("evidenceFrame") is not None:
                acquisition += f"&frame={chapter['evidenceFrame']}"
            use = dict(
                title=f"{case['title']} · {chapter['title']}",
                acquisition=acquisition + "#exam",
                part=row["part"],
                companion=row["assetkit_relation"] == "companion-only",
            )
        if use:
            exports[export_id]["uses"].append(use)
    declared = {
        owner: [
            dict(id=revision, exports=[exports[key] for key in sorted(exports)])
            for revision, exports in sorted(revisions.items())
        ]
        for owner, revisions in sorted(owners.items())
    }
    return declared, source_paths
