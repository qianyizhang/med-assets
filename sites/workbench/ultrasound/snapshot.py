"""Project verified ultrasound teaching uses into the Workbench inventory."""

import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from med_assets.artifacts import repo_file
from med_assets.ultrasound import AXES
from med_assets.ultrasound.player import PLAYER_PREFIX
from assetkit.ultrasound.chapter_survey import WAVES, fully_pinned_worked_chapters, scene_path
from assetkit.ultrasound.schema import ACCURACY_FILES

from assetkit.package_records import record_assets
from assetkit.registry import AssetRegistry

TORSO_BATCH = "asset-reviews/pregnancy-torsos-wave-5a/reviews.json"
TORSO_STAGES = {
    "Early pregnancy": "7–12 weeks",
    "Late first trimester": "7–12 weeks",
    "Mid-trimester": "20 weeks",
    "Third trimester": "32 weeks",
}
WORKED_OVERLAY_ORIGIN = "http://127.0.0.1:8875"
ADDITIVE_WORKED_OVERLAY_ORIGIN = "http://127.0.0.1:8877"
ADDITIVE_ACCURACY_FILES = (("authoredAccuracy", "authored-accuracy.json"),)


@dataclass(frozen=True)
class SnapshotRelease:
    registry: AssetRegistry
    catalog: dict
    gate: dict
    routes: dict
    canonical_worked: bool


def project_snapshot(repo, player, *, draft, worked_tours, standalone_tours, rows, release):
    """Return the inventory and source paths from verified release inputs and disposed rows.

    Recipe previews are written under the staged player's Development directory.
    The draft, tour declarations and release facts are read-only inputs.
    """
    _check_chapter_bindings(draft, release.catalog)
    worked_hashes = draft["sweepHashes"]
    standalone_hashes = {
        tour["id"]: {
            part: sha256((player / scene_path(tour, part)).read_bytes()).hexdigest()
            for part in ["torso", *(row["id"] for row in tour["parts"])]
        }
        for tour in standalone_tours
    }
    documents = {}
    exports = _governed_exports(repo, worked_tours, worked_hashes, release.registry, documents)
    exports.update(
        _governed_exports(repo, standalone_tours, standalone_hashes, release.registry, documents)
    )
    active = {tour["id"]: tour for tour in standalone_tours}
    worked = []
    for tour in worked_tours:
        sweep = tour["id"]
        matched = {
            part: pin
            for part, pin in active[sweep].get("sceneAssets", {}).items()
            if worked_hashes[sweep].get(part) == standalone_hashes[sweep][part]
        }
        projected_tour = dict(tour)
        if matched:
            projected_tour["matchedStandaloneExports"] = (
                tour.get("matchedStandaloneExports", {}) | matched
            )
        worked.append(projected_tour)

    manifest = dict(draft, sweepHashes=standalone_hashes, workedCoverage=_worked_coverage(rows))
    cases = manifest["cases"]
    release_files = {
        path.removeprefix(PLAYER_PREFIX): identity for path, identity in release.routes.items()
    }
    review = _project_review(player, standalone_tours, manifest, release_files)
    manifest["reviewSnapshot"] = review
    manifest["coverage"] = _project_coverage(rows, cases, release.gate)
    if release.canonical_worked:
        manifest["workedAcquisitions"] = _project_worked_acquisitions(
            cases, release.catalog, release.routes
        )
    manifest["declaredAssets"], source_paths = _project_assets(
        rows, cases, review, release.registry, repo, player / "development"
    )
    manifest.update(
        workedRoot="worked/",
        workedSweeps=worked,
        exports=exports,
        exceptions=release.gate["approvedExceptions"],
    )
    source_paths.update(documents)
    return manifest, source_paths


def _check_chapter_bindings(draft, catalog):
    bound = {
        case: {
            chapter: {part: row["chapterSha256"] for part, row in parts.items()}
            for chapter, parts in chapters.items()
        }
        for case, chapters in draft["chapterMeshBindings"].items()
    }
    if catalog["chapterMeshBindings"] != bound:
        raise ValueError("Worked chapter fingerprints differ from the frozen Gallery catalog")


def _governed_exports(repo, tours, hashes, registry, documents):
    exports = {}
    for tour in tours:
        for part, pin in tour.get("sceneAssets", {}).items():
            key = export_key(pin)
            resolved = registry.resolve_export(pin["asset"], pin["revision"], pin["export"])
            if not resolved or resolved[2].sha256 != hashes[tour["id"]].get(part):
                raise ValueError(f"{tour['id']}/{part}: delivered geometry differs from {key}")
            if key in exports:
                continue
            asset, revision, export = resolved
            path = asset.source_manifest
            if path not in documents:
                owner = repo_file(repo, path)
                _, assets = record_assets(json.loads(owner.read_bytes()), owner)
                documents[path] = {item["assetId"]: item for item in assets}
            native = next(r for r in documents[path][asset.id]["revisions"]
                          if r["revisionId"] == revision.id)
            frame = export.frame or revision.frame
            exports[key] = dict(
                asset=asset.id,
                title=asset.title,
                record=path,
                revision=revision.id,
                export=export.id,
                sha256=export.sha256,
                bytes=export.bytes,
                triangles=export.triangles,
                sourceIds=native.get("sourceIds", []),
                license=revision.provenance.license,
                frame=frame.to_dict() if frame else None,
            )
    return exports


def _worked_coverage(rows):
    visits = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["surface"] == "worked":
            visits[row["unit"]][row["chapter"]].append(row)
    return {
        visit: {
            chapter: dict(
                primary=sum(
                    bool(r["assetkit_ref"]) and r["assetkit_relation"] != "unmigrated-gap"
                    for r in parts
                    if r["role"] == "primary-3d"
                ),
                companion=sum(r["assetkit_relation"] == "companion-only" for r in parts),
                fullyPinned=bool(fully_pinned_worked_chapters(parts)),
                gaps=sum(
                    r["assetkit_relation"] == "unmigrated-gap"
                    for r in parts
                    if r["role"] in ("primary-3d", "section-input")
                ),
            )
            for chapter, parts in chapters.items()
        }
        for visit, chapters in visits.items()
    }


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

    namespace = receipt.get("routeNamespace", "")
    if namespace and (not re.fullmatch(r"wave5[c-e]-", namespace) or proof is None):
        raise ValueError("Additive Worked overlays require a verified wave namespace")
    origin = ADDITIVE_WORKED_OVERLAY_ORIGIN if namespace else WORKED_OVERLAY_ORIGIN
    receipt_routes = receipt["addedRoutes"] if namespace else receipt["replacedRoutes"]
    index = json.loads(routes) if namespace else None
    duplex = None
    if "duplex" in receipt:
        route = receipt["duplex"]["route"]
        report = "verification/duplex-verification.json"
        if (
            proof is None
            or index is None
            or route != "/ultrasound-player/wave5c/carotid-survey/"
            or route not in receipt_routes
            or route not in index
        ):
            raise ValueError("Invalid opt-in bilateral duplex route")
        checked = proof["duplex"]
        if (checked["route"] != route or checked["stations"] != len(set(receipt["duplex"]["stations"]))
                or sha256((path.parent / report).read_bytes()).hexdigest() != checked["reportSha256"]):
            raise ValueError("Opt-in duplex verification differs from the overlay receipt")
        duplex = dict(url=origin + route, stations=checked["stations"], evidence=f"{origin}/{report}")

    cardiac = None
    if "cardiac" in receipt:
        route = receipt["cardiac"]["route"]
        report = "verification/cardiac-verification.json"
        if (
            proof is None
            or index is None
            or namespace != "wave5e-"
            or route != "/ultrasound-player/wave5e/cardiac/"
            or route not in receipt_routes
            or route not in index
        ):
            raise ValueError("Invalid opt-in standalone cardiac route")
        checked = proof["cardiac"]
        views = receipt["cardiac"]["views"]
        if (
            checked["route"] != route
            or len(views) != 17
            or len(set(views)) != 17
            or checked["views"] != 17
            or sha256((path.parent / report).read_bytes()).hexdigest() != checked["reportSha256"]
        ):
            raise ValueError("Opt-in cardiac verification differs from the overlay receipt")
        cardiac = dict(url=origin + route, views=checked["views"], evidence=f"{origin}/{report}")

    visits = []
    for visit in receipt["visits"]:
        route = visit["route"]
        key = visit["id"]
        visit_namespace = visit.get("routeNamespace", namespace)
        if not (
            re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key)
            and re.fullmatch(r"/ultrasound-player/worked/tours/[a-z0-9-]+/[a-z0-9-]+\.html", route)
            and (visit_namespace == namespace or re.fullmatch(r"wave5[c-e]-", visit_namespace)
                 and visit_namespace < namespace)
            and route.endswith(f"/{visit_namespace}{key}.html")
            and route in receipt_routes
            and (index is None or route in index)
        ):
            raise ValueError("Invalid opt-in Worked route")
        links = {}
        if proof:
            evidence = proof["visits"][key]
            for name, file in ACCURACY_FILES + ADDITIVE_ACCURACY_FILES:
                if name not in evidence:
                    continue
                relative = f"verification/{key}/{file}"
                if sha256((path.parent / relative).read_bytes()).hexdigest() != evidence[name]:
                    raise ValueError(f"Worked overlay accuracy receipt changed: {key}/{file}")
                links[name] = f"{origin}/{relative}"
            if not links:
                raise ValueError(f"Missing Worked overlay accuracy receipt: {key}")
        chapters = [dict(chapter, url=(f"{origin}{route}?" + urlencode({
            "chapter": chapter["id"], "frame": chapter["frame"],
        }) + "#exam")) for chapter in visit["chapters"]]
        held = visit.get("heldChapters", {})
        visits.append(dict(id=key, title=visit["title"], chapters=chapters, evidence=links,
                           heldChapters=held))
    return dict(
        status="Verified" if proof else "Assembled",
        wave=namespace[4:6].upper() if namespace else "5B",
        controlChapters=proof["controls"] if proof else None,
        receiptSha256=receipt_sha256,
        receiptUrl=f"{origin}/overlay-receipt.json",
        verificationUrl=f"{origin}/verification/verification.json" if proof else None,
        visits=visits,
        duplex=duplex,
        cardiac=cardiac,
    )


def _project_worked_acquisitions(cases, catalog, routes):
    """Project exact playback links alongside the separate historical review frames."""
    registered = catalog["registeredAcquisitions"]
    indexed = {case["id"]: case for case in cases}
    canonical = {
        visit["id"]: PLAYER_PREFIX + "worked/" + visit["route"] for visit in catalog["visits"]
    }
    visits = {}

    def saved_url(route, chapter, frame):
        if route not in routes or type(frame) is not int or frame < 0:
            raise ValueError(f"Invalid canonical Worked playback: {route}/{chapter}")
        query = urlencode({"chapter": chapter, "frame": frame})
        return f"{route.removeprefix(PLAYER_PREFIX)}?{query}#exam"

    for visit in registered["visits"]:
        key = visit["id"]
        case = indexed.get(key)
        route = visit["route"]
        if case is None or key in visits or route != canonical.get(key):
            raise ValueError(f"Canonical Worked route differs from Coverage: {key}")
        chapter_frames = {chapter["id"]: chapter["frame"] for chapter in visit["chapters"]}
        held = visit.get("heldChapters", {})
        chapters = {chapter["id"]: chapter for chapter in case["chapters"]}
        if (
            len(chapter_frames) != len(visit["chapters"])
            or chapter_frames.keys() & held.keys()
            or chapters.keys() != chapter_frames.keys() | held.keys()
        ):
            raise ValueError(f"Canonical Worked chapters differ from Coverage: {key}")
        links = {
            chapter: dict(url=saved_url(route, chapter, frame), held=False)
            for chapter, frame in chapter_frames.items()
        }
        ordinary = f"{PLAYER_PREFIX}worked/{case['url']}"
        for chapter, hold in held.items():
            # Wave 5B holds inherit the archived chapter frame. Later seals carry the exact ordinary URL.
            frame = chapters[chapter]["evidenceFrame"]
            if "route" in hold:
                target = urlsplit(hold["route"])
                query = parse_qs(target.query, keep_blank_values=True)
                frames = query.get("frame", [])
                if (
                    target.path != ordinary
                    or target.scheme
                    or target.netloc
                    or target.fragment
                    or query.keys() != {"chapter", "frame"}
                    or query["chapter"] != [chapter]
                    or len(frames) != 1
                    or not re.fullmatch(r"[0-9]+", frames[0])
                ):
                    raise ValueError(f"Invalid ordinary Worked playback: {key}/{chapter}")
                frame = int(frames[0])
            links[chapter] = dict(url=saved_url(ordinary, chapter, frame), held=True)
        visits[key] = links

    standalone = {}
    for wave in registered.get("waves", {}).values():
        for key, scope in wave["standalone"].items():
            route = scope["receipt"]["route"]
            if key in standalone or not route.startswith(PLAYER_PREFIX) or route not in routes:
                raise ValueError(f"Invalid canonical standalone playback: {key}")
            standalone[key] = route.removeprefix(PLAYER_PREFIX)
    return dict(visits=visits, standalone=standalone)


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
    if "evidenceFrames" in review:
        frames = review["evidenceFrames"]
        if not isinstance(frames, list) or not frames or any(type(f) is not int or not 0 <= f < 49 for f in frames):
            raise ValueError(f"Invalid saved review frames for {sweep}/{binding}")
        return list(dict.fromkeys(frames))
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
            if record.get("meshSha256") != digest or record["revision"] not in (digest, binding) or record.get("pose") != pin.get("pose"):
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


def _project_review(player, tours, manifest, release_files):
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
            context_pin = tour.get("sceneAssets", {}).get(context_id, {})
            context = (
                dict(
                    path=tour["meshPaths"][context_id],
                    **({"pose": context_pin["pose"], "ref": context_pin} if context_pin.get("pose") else {}),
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
                geometry=f"{digest}/{float(scale)}" + (f"/{pin['pose']}" if "pose" in pin else ""),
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


def _project_coverage(rows, cases, gate):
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

    case_waves = {case["id"]: WAVES[case["owner"]] for case in cases}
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


def _project_assets(rows, cases, review, registry, repo, staging):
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
